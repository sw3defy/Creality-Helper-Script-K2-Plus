#!/usr/bin/env python3
"""Resume an interrupted Stock First uninstall with bounded durable batches.

The original schema-2 journal remains the authority. A private sidecar records
the only range in which uncommitted unlinks may exist. Keep this tool available
until the original recovery and direct-Git cleanup both complete.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import sys
import types

ROOT = "/mnt/UDISK"
APP = ROOT + "/stock-first-helper"
WORK = ROOT + "/.stock-first-uninstall-batch"
SIDE = WORK + "/batch.json"
JOURNAL = ROOT + "/.stock-first-recovery.json"
BATCH = 128
CLEANUP_SHA256 = "4a33988655fe440ef1f24bfb8f2fbc2d50d9f07dd362925083223045a2354f71"
sys.dont_write_bytecode = True


def protected(path, mode):
    if os.path.realpath(path) != os.path.abspath(path):
        raise ValueError("A recovery path contains a symbolic link")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid or info.st_gid or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != mode):
            raise ValueError("A recovery file has unsafe metadata")
        if info.st_size > 16 * 1024 * 1024:
            raise ValueError("A recovery file exceeds the supported size")
        data = stream.read(info.st_size + 1)
        after = os.fstat(stream.fileno())
        if (len(data) != info.st_size or
                (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns) !=
                (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
            raise ValueError("A recovery file changed while being read")
        return data


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise ValueError("Recovery support is unavailable")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def bind(journal, start, end, tool_hash):
    return {"schema": 1, "transaction": journal["transaction"],
            "registry_digest": journal["registry_digest"],
            "checker_manifest_digest": journal["checker_manifest_digest"],
            "start": start, "end": end, "tool_sha256": tool_hash}


def validate_batch(value, journal, tool_hash):
    if not isinstance(value, dict):
        raise ValueError("Invalid batch record")
    start, end = value.get("start"), value.get("end")
    if (type(start) is not int or type(end) is not int or
            not 0 <= start < end <= len(journal["entries"]) or end-start > BATCH or
            value != bind(journal, start, end, tool_hash) or
            (journal["phase"], journal["cursor"]) not in
            (("unlinking", start), ("removing", end))):
        raise ValueError("Batch and uninstall journal do not match")
    return start, end


def make_manager(recovery, bootstrap, ui, tool_hash, side=SIDE):
    class Batched(recovery.RecoveryManager):
        batch = None

        def clear_batch(self):
            os.unlink(side)
            bootstrap._sync_directory(os.path.dirname(side))
            self.batch = None

        def _write_journal(self, journal):
            phase, cursor = journal["phase"], journal["cursor"]
            if phase == "unlinking":
                if self.batch is None:
                    end = min(cursor + BATCH, len(journal["entries"]))
                    # Publish the original durable intent before the range.
                    super()._write_journal(journal)
                    value = bind(journal, cursor, end, tool_hash)
                    recovery._write_atomic(side, value)
                    self.batch = (cursor, end)
                elif not self.batch[0] <= cursor < self.batch[1]:
                    raise ValueError("Uninstall cursor left its durable batch")
                return
            if phase == "removing" and self.batch is not None:
                if not self.batch[0] < cursor <= self.batch[1]:
                    raise ValueError("Uninstall cursor left its durable batch")
                if cursor == self.batch[1]:
                    # Original code synchronizes each removed file's parent
                    # before reaching this checkpoint.
                    super()._write_journal(journal)
                    self.clear_batch()
                return
            if self.batch is not None:
                raise ValueError("Unfinished batch at a phase boundary")
            return super()._write_journal(journal)

        def _resume_uninstall(self, journal, fault_hook=None):
            if os.path.lexists(side):
                bootstrap.reject_symlink_components(side)
                value = json.loads(protected(side, 0o600))
                start, end = validate_batch(value, journal, tool_hash)
                bundle = self._verify_checker_bundle(journal)
                self._load_reference_module(os.path.join(bundle, "scripts", "stock-first-reference.py"))
                if not self._verify_library_history():
                    raise ValueError("Recovery history is not verified")
                safe, reason = recovery.evaluate_static_uninstall_status(self.state_probe())
                healthy, native_reason = self.native_check()
                if not safe or not healthy:
                    raise ValueError(reason if not safe else native_reason)
                if self._run_checker_bundle(bundle) != 0:
                    raise ValueError("Stock integrity is not verified")
                entries = journal["entries"]
                if (entries[-2]["path"] != bootstrap.REGISTRY_NAME or
                        entries[-1]["path"] != "scripts/stock-first-recovery.py"):
                    raise ValueError("Unexpected uninstall ordering")
                known = {item["path"] for item in entries}
                dirs = {"bin", "scripts/integrity", "scripts",
                        "scripts/stock-first-feature-payload", "references/approved-v3",
                        "references", "review-candidate"}
                if any(p.startswith("scripts/companion-native-wheels/") for p in known):
                    dirs.add("scripts/companion-native-wheels")
                dirs.update(bootstrap.feature_directories(journal["registry_snapshot"]))
                if os.path.lexists(self.app_root):
                    recovery._secure_dir(self.app_root, 0o700)
                for parent, children, names in os.walk(self.app_root, followlinks=False):
                    for name in children:
                        path = os.path.join(parent, name)
                        if os.path.relpath(path, self.app_root) not in dirs:
                            raise ValueError("An unknown directory blocks recovery")
                        recovery._secure_dir(path, 0o700)
                    if any(os.path.relpath(os.path.join(parent, n), self.app_root) not in known
                           for n in names):
                        raise ValueError("An unknown file blocks recovery")
                for i, item in enumerate(entries):
                    path = os.path.join(self.app_root, *item["path"].split("/"))
                    exists = os.path.lexists(path)
                    if (i < start and exists) or (i >= end and not exists):
                        raise ValueError("Files outside the durable batch changed")
                    if exists:
                        bootstrap.reject_symlink_components(path)
                        recovery._secure_regular(path, item)
                if journal["phase"] == "unlinking":
                    for item in entries[start:end]:
                        path = os.path.join(self.app_root, *item["path"].split("/"))
                        if os.path.lexists(path):
                            bootstrap.reject_symlink_components(path)
                            recovery._secure_regular(path, item)
                            self.unlink(path)
                            bootstrap._sync_directory(os.path.dirname(path))
                    journal["cursor"], journal["phase"] = end, "removing"
                    super()._write_journal(journal)
                elif any(os.path.lexists(os.path.join(self.app_root, *i["path"].split("/")))
                         for i in entries[start:end]):
                    raise ValueError("A committed batch contains reappeared files")
                self.clear_batch()
            return super()._resume_uninstall(journal, fault_hook=fault_hook)
    return Batched(APP, ui, bootstrap_module=bootstrap)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if os.geteuid() != 0 or not re.fullmatch(r"[0-9a-f]{64}", args.sha256):
        raise ValueError("Root and the independently verified tool digest are required")
    if os.path.abspath(__file__) != WORK + "/recover.py":
        raise ValueError("Run only from the protected recovery directory")
    info = os.lstat(WORK)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid or info.st_gid or
            stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("The recovery directory is unsafe")
    if hashlib.sha256(protected(__file__, 0o700)).hexdigest() != args.sha256:
        raise ValueError("The recovery tool digest differs")
    if os.path.lexists(JOURNAL):
        raw = json.loads(protected(JOURNAL, 0o600))
        key, digest = raw.get("checker_bundle"), raw.get("checker_manifest_digest")
        if not all(isinstance(v, str) and re.fullmatch(r"[0-9a-f]{64}", v)
                   for v in (key, digest)):
            raise ValueError("Invalid retained recovery identity")
        matches = []
        library = ROOT + "/stock-reference"
        for name in os.listdir(library):
            if not re.fullmatch(r"approved-recovery-v[0-9]+", name):
                continue
            bundle = os.path.join(library, name, key)
            manifest = os.path.join(bundle, "manifest.json")
            if os.path.lexists(manifest) and hashlib.sha256(protected(manifest, 0o600)).hexdigest() == digest:
                matches.append(bundle)
        if len(matches) != 1:
            raise ValueError("The exact retained recovery bundle is unavailable")
        bundle = matches[0]
        manifest = json.loads(protected(bundle + "/manifest.json", 0o600))
        bootpath = bundle + "/bin/stock-first-bootstrap.py"
        if hashlib.sha256(protected(bootpath, 0o700)).hexdigest() != manifest["files"]["bin/stock-first-bootstrap.py"]:
            raise ValueError("Retained bootstrap identity differs")
        bootstrap = load_module(bootpath, "stock_first_batch_bootstrap")
        bootstrap.verify_retained_recovery(bundle, key, manifest["build_fingerprint"])
        recovery = load_module(bundle + "/scripts/stock-first-recovery.py", "stock_first_batch_recovery")
        # The installed service, bootstrap and route helper may already have
        # been removed. Run the same read-only route check with the verified
        # independent helper and the journal's validated ownership receipt.
        util = recovery.importlib.util
        route_relative = "scripts/stock-first-feature-payload/camera-nginx-routes.py"
        route_path = os.path.join(bundle, *route_relative.split("/"))
        if hashlib.sha256(protected(route_path, 0o700)).hexdigest() != manifest["files"][route_relative]:
            raise ValueError("Retained camera route helper identity differs")
        routes = load_module(route_path, "stock_first_batch_camera_routes")
        class RouteCheckLoader:
            def create_module(self, spec):
                return None
            def exec_module(self, module):
                def registered_camera_route_state(app_root, registry):
                    route = registry["features"]["camera"]["nginx_route"]
                    _current, state = routes._validate_live(routes.NGINX_CONFIG_PATH, route)
                    return state
                module.registered_camera_route_state = registered_camera_route_state
        class SafeUtil:
            def __getattr__(self, name):
                return getattr(util, name)
            def spec_from_file_location(self, name, path, *a, **kw):
                if (name == "stock_first_camera_route_uninstall_resume" and
                        path == APP + "/scripts/stock-first-feature-service.py"):
                    return util.spec_from_loader(name, RouteCheckLoader())
                return util.spec_from_file_location(name, path, *a, **kw)
        recovery.importlib = types.SimpleNamespace(util=SafeUtil())
        ui = bootstrap._load_ui(bundle).TerminalUI()
        manager = make_manager(recovery, bootstrap, ui, args.sha256)
        if not manager.run(independent_root=bundle):
            raise ValueError("Uninstall resume was not completed")
    elif os.path.lexists(APP) or os.path.lexists(SIDE):
        raise ValueError("No matching uninstall journal; preserve recovery for review")
    cleanup = ROOT + "/.stock-first-direct-cleanup/resume.py"
    if os.path.lexists(cleanup):
        if hashlib.sha256(protected(cleanup, 0o700)).hexdigest() != CLEANUP_SHA256:
            raise ValueError("The registered Git cleanup helper changed")
        subprocess.run([sys.executable, "-B", cleanup, "--resume"], check=True)
    if os.path.lexists(APP) or os.path.lexists(JOURNAL) or os.path.lexists(SIDE):
        raise ValueError("Uninstall cleanup remains pending")
    print("Batched uninstall and registered Git cleanup completed.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print("Recovery stopped safely:", error, file=sys.stderr, flush=True)
        sys.exit(1)

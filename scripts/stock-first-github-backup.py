#!/usr/bin/env python3
"""Private GitHub configuration snapshots. Never send raw configuration or credentials."""

import base64
import hashlib
import json
import math
import os
import re
import stat
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import uuid

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REMOTE_PATH = "stock-first-config-backups/configuration.json"
FORMAT = "stock-first-sanitized-config-v1"
MAX_BYTES = 2 * 1024 * 1024
TOKEN = re.compile(r"github_pat_[A-Za-z0-9_]{20,255}\Z")
REPO = re.compile(r"https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/([A-Za-z0-9_.-]{1,100})(?:\.git)?/?\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
NUMBER = re.compile(r"[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]{1,3})?\Z")
SECTIONS = {
    "printer": {"max_velocity", "max_accel", "square_corner_velocity", "max_z_velocity", "max_z_accel"},
    "input_shaper": {"shaper_freq_x", "shaper_freq_y", "damping_ratio_x", "damping_ratio_y"},
    "extruder": {"nozzle_diameter", "filament_diameter", "rotation_distance", "microsteps",
                 "min_temp", "max_temp", "pressure_advance"},
    "heater_bed": {"min_temp", "max_temp"},
}
for axis in ("x", "y", "z"):
    SECTIONS["stepper_" + axis] = {"rotation_distance", "microsteps", "full_steps_per_rotation",
        "position_min", "position_max", "position_endstop", "homing_speed", "second_homing_speed"}
FILES = frozenset(("printer.cfg", "printer_params.cfg", "input_shaper.cfg"))


def repository(url):
    match = REPO.fullmatch(url) if isinstance(url, str) else None
    name = match[2][:-4] if match and match[2].endswith(".git") else match[2] if match else ""
    if not match or name in ("", ".", "..") or ".." in name:
        raise ValueError("Enter a public-format HTTPS GitHub repository URL without credentials.")
    return match[1] + "/" + name


def sanitize(text):
    """Reconstruct only approved numeric fields. Drop comments, includes and all G-code."""
    section = None
    values = {}
    for line in text.splitlines():
        if line.lstrip().startswith("["):
            candidate = line[1:-1] if line.startswith("[") and line.endswith("]") else ""
            section = candidate if candidate in SECTIONS else None
        elif section and line and not line[0].isspace():
            match = re.fullmatch(r"([a-z_]+)\s*[:=]\s*([^#;\s]+)\s*(?:[#;].*)?", line)
            if match and match[1] in SECTIONS[section] and NUMBER.fullmatch(match[2]):
                value = float(match[2])
                if math.isfinite(value) and abs(value) <= 1e9:
                    values.setdefault(section, {})[match[1]] = format(value, ".12g")
    return "".join("[{}]\n{}\n".format(section, "".join(
        "{}: {}\n".format(key, value) for key, value in sorted(fields.items())))
        for section, fields in sorted(values.items()))


def snapshot_payload(archive_path):
    files = {}
    with zipfile.ZipFile(archive_path) as archive:
        for name in sorted(FILES):
            member = "config/" + name
            try:
                info = archive.getinfo(member)
            except KeyError:
                continue
            if info.file_size > MAX_BYTES or info.flag_bits & 1:
                raise ValueError("A configuration file exceeds the review limit.")
            content = sanitize(archive.read(member).decode("utf-8"))
            if content:
                files[name] = content
    if not files:
        raise ValueError("No supported non-sensitive configuration fields were found.")
    return {"format": FORMAT, "files": files}


def validate_payload(payload):
    if (not isinstance(payload, dict) or set(payload) != {"format", "files"} or
            payload["format"] != FORMAT or not isinstance(payload["files"], dict) or
            not payload["files"] or not set(payload["files"]).issubset(FILES)):
        raise ValueError("The remote snapshot format is not recognized.")
    for text in payload["files"].values():
        if not isinstance(text, str) or len(text) > MAX_BYTES or sanitize(text) != text:
            raise ValueError("The remote snapshot contains unsupported content.")
    return payload


def canonical(payload):
    return (json.dumps(validate_payload(payload), sort_keys=True, indent=2) + "\n").encode()


def _snapshot_archive(payload, path, canonical_json):
    """Build a private archive of reconstructed values, never original file bytes."""
    payload = validate_payload(payload)
    entries = {}
    with open(path, "xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
            for name, text in sorted(payload["files"].items()):
                data = text.encode()
                entries[name] = {"kind": "file", "mode": 0o600, "uid": 0, "gid": 0,
                                 "mtime_ns": 0, "size": len(data),
                                 "sha256": hashlib.sha256(data).hexdigest()}
                archive.writestr("config/" + name, data)
            archive.writestr("manifest.json", canonical_json({"schema": 1, "entries": entries}))
    return path


class RemoteError(RuntimeError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class GitHub:
    """Only fixed GitHub API routes. Errors never contain response bodies or tokens."""
    def __init__(self, url, token, opener=None):
        self.repo = repository(url)
        if not isinstance(token, str) or not TOKEN.fullmatch(token):
            raise ValueError("Use a repository-scoped fine-grained GitHub token.")
        self._token = token
        self._opener = opener or urllib.request.build_opener(
            urllib.request.ProxyHandler({}), _NoRedirect())

    def request(self, method, suffix, data=None, missing=False):
        if suffix == "@user" and method == "GET" and data is None:
            url = "https://api.github.com/user"
        elif (suffix and not suffix.startswith("/")) or "://" in suffix or ".." in suffix:
            raise RemoteError("Invalid GitHub API route.")
        else:
            url = "https://api.github.com/repos/" + self.repo + suffix
        body = json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(url, data=body, method=method, headers={
            "Authorization": "Bearer " + self._token, "Accept": "application/vnd.github+json",
            "User-Agent": "Stock-First-Helper", "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json"})
        try:
            with self._opener.open(request, timeout=8) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise RemoteError("GitHub response exceeds the size limit.")
            return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as error:
            if missing and error.code == 404:
                return None
            raise RemoteError("GitHub rejected the request (HTTP {}).".format(error.code)) from None
        except (OSError, ValueError, urllib.error.URLError):
            raise RemoteError("GitHub is unavailable or returned invalid data.") from None

    def verify_private(self):
        info = self.request("GET", "")
        user = self.request("GET", "@user")
        if (not isinstance(info, dict) or info.get("private") is not True or
                info.get("visibility") != "private" or
                str(info.get("full_name", "")).casefold() != self.repo.casefold() or
                not isinstance(user, dict) or not isinstance(user.get("login"), str) or
                user["login"].casefold() != self.repo.split("/")[0].casefold() or
                not isinstance(info.get("permissions"), dict) or
                info["permissions"].get("push") is not True):
            raise RemoteError("A private repository with write access could not be verified.")
        branch = info.get("default_branch")
        if (not isinstance(branch, str) or not re.fullmatch(r"[A-Za-z0-9_/-][A-Za-z0-9._/-]{0,99}", branch)
                or ".." in branch or "//" in branch or branch.endswith(("/", ".", ".lock"))):
            raise RemoteError("The repository default branch is invalid.")
        return branch

    def _write(self, method, suffix, data):
        self.verify_private()
        result = self.request(method, suffix, data)
        if not isinstance(result, dict):
            raise RemoteError("GitHub returned an invalid write response.")
        return result

    def history(self):
        self.verify_private()
        return self.request("GET", "/commits?path=" + urllib.parse.quote(REMOTE_PATH, safe="") + "&per_page=30")

    def read(self, commit=None):
        branch = self.verify_private()
        if commit is not None and (not isinstance(commit, str) or not SHA.fullmatch(commit)):
            raise RemoteError("Select a valid commit.")
        ref = commit or branch
        item = self.request("GET", "/contents/" + REMOTE_PATH + "?ref=" +
                            urllib.parse.quote(ref, safe=""), missing=True)
        if item is None:
            return None
        if (not isinstance(item, dict) or item.get("type") != "file" or
                item.get("encoding") != "base64" or not isinstance(item.get("content"), str)):
            raise RemoteError("The remote backup path is not a supported file.")
        try:
            raw = base64.b64decode(item["content"], validate=False)
            if len(raw) > MAX_BYTES:
                raise ValueError()
            return validate_payload(json.loads(raw))
        except (ValueError, TypeError):
            raise RemoteError("The remote backup is not a recognized sanitized snapshot.") from None

    def upload(self, payload):
        data = canonical(payload)
        branch = self.verify_private()
        ref_path = "/git/ref/heads/" + urllib.parse.quote(branch, safe="/")
        ref = self.request("GET", ref_path)
        head = ref.get("object", {}).get("sha") if isinstance(ref, dict) else None
        if not isinstance(head, str) or not SHA.fullmatch(head):
            raise RemoteError("Initialize the private repository with a README before uploading.")
        existing = self.read(head)
        if existing is not None and canonical(existing) == data:
            return "unchanged"
        commit = self.request("GET", "/git/commits/" + head)
        tree = commit.get("tree", {}).get("sha") if isinstance(commit, dict) else None
        if not isinstance(tree, str) or not SHA.fullmatch(tree):
            raise RemoteError("The repository tree could not be verified.")
        blob = self._write("POST", "/git/blobs", {"content": base64.b64encode(data).decode(),
                                                   "encoding": "base64"}).get("sha")
        if not isinstance(blob, str) or not SHA.fullmatch(blob):
            raise RemoteError("GitHub did not return a valid blob.")
        new_tree = self._write("POST", "/git/trees", {"base_tree": tree, "tree": [
            {"path": REMOTE_PATH, "mode": "100644", "type": "blob", "sha": blob}]}).get("sha")
        if not isinstance(new_tree, str) or not SHA.fullmatch(new_tree):
            raise RemoteError("GitHub did not return a valid tree.")
        message = "Stock First configuration snapshot " + time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
        new_commit = self._write("POST", "/git/commits", {"message": message,
                                "tree": new_tree, "parents": [head]}).get("sha")
        if not isinstance(new_commit, str) or not SHA.fullmatch(new_commit):
            raise RemoteError("GitHub did not return a valid commit.")
        # Never force. A concurrent change fails and is reviewed on the next run.
        self._write("PATCH", "/git/refs/heads/" + urllib.parse.quote(branch, safe="/"),
                    {"sha": new_commit, "force": False})
        return "uploaded"


def settings(value):
    if (not isinstance(value, dict) or set(value) != {"url", "interval_minutes", "on_change"} or
            type(value["interval_minutes"]) is not int or
            not 15 <= value["interval_minutes"] <= 10080 or
            type(value["on_change"]) is not bool):
        raise ValueError("Invalid backup settings.")
    repository(value["url"])
    return value


def _owned(root, core, registry, filename):
    path = "features/github-backup/" + filename
    entries = [item for item in registry["features"].get("github-backup", {}).get("owned_paths", [])
               if item.get("path") == path]
    if len(entries) != 1 or entries[0]["mode"] != 0o600:
        raise ValueError("Backup settings are not registered.")
    core.reject_symlink_components(os.path.join(root, *path.split("/")))
    absolute = os.path.join(root, *path.split("/"))
    fd = os.open(absolute, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (0, 0, 0o600) or
                info.st_size > 8192):
            raise ValueError("Backup settings have unsafe metadata.")
        data = os.read(fd, 8193)
        if hashlib.sha256(data).hexdigest() != entries[0]["sha256"]:
            raise ValueError("Backup settings differ from ownership.")
        return json.loads(data)
    finally:
        os.close(fd)


def connection(root, core, registry):
    config = settings(_owned(root, core, registry, "settings.json"))
    secret = _owned(root, core, registry, "credentials.json")
    if not isinstance(secret, dict) or set(secret) != {"token"}:
        raise ValueError("Backup credentials are invalid.")
    return config, GitHub(config["url"], secret["token"])


def run_backup(root, core, recovery, backup, git, entware, baseline, *, remote=True):
    """Create local history first. A remote failure never removes the local result."""
    udisk = os.path.dirname(root)
    with core.operation_lock(udisk):
        registry_path = os.path.join(root, core.REGISTRY_NAME)
        core.secure_file(registry_path)
        registry = core.load_json_unique(registry_path)
        core.validate_registry_data(registry, root, verify_files=False)
        manager = recovery.RecoveryManager(root, None, bootstrap_module=core)
        manager._require_no_owned_exchange()
        safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
        if not safe:
            raise ValueError(reason)
        manager._verify_feature_scope("github-backup")
        manager._verify_feature_scope("entware")
        config, client = connection(root, core, registry)
        collected = []

        def transform(path, stage):
            payload = snapshot_payload(path)
            collected.append(payload)
            return _snapshot_archive(payload, os.path.join(stage, "sanitized.zip"), backup._canonical)

        local = git.create_git_backup(udisk, os.path.join(udisk, "printer_data", "config"),
            backup, baseline._rename_noreplace, sandbox=lambda stage: entware.git_sandbox(
                root, registry, stage), snapshot_transform=transform, skip_unchanged=True,
            directory=git.GITHUB_DIRECTORY)
        if not collected:
            raise ValueError("The local snapshot was not produced.")
        if not remote:
            return bool(local), "not requested"
        try:
            return bool(local), client.upload(collected[0])
        except RemoteError:
            return bool(local), "remote unavailable; local history retained"


def import_review(payload, udisk, backup, rename_noreplace):
    """Import only sanitized data as a private archive for Option 20 review."""
    payload = validate_payload(payload)
    root = backup._open_directory(udisk)
    try:
        try:
            os.mkdir(backup.BACKUP_DIRECTORY, 0o700, dir_fd=root)
            os.fsync(root)
        except FileExistsError:
            pass
        folder = os.open(backup.BACKUP_DIRECTORY, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                         dir_fd=root)
        try:
            info = os.fstat(folder)
            if (info.st_uid != 0 or info.st_gid != 0 or stat.S_IMODE(info.st_mode) != 0o700 or
                    backup._mount_id(folder) != backup._mount_id(root)):
                raise ValueError("The private backup directory is unsafe.")
        finally:
            os.close(folder)
    finally:
        os.close(root)
    directory = os.path.join(udisk, backup.BACKUP_DIRECTORY)
    with tempfile.TemporaryDirectory(prefix=".review-", dir=directory) as temp:
        path = os.path.join(temp, "snapshot.zip")
        entries = {}
        with open(path, "xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
                for name, text in sorted(payload["files"].items()):
                    data = text.encode()
                    entries[name] = {"kind": "file", "mode": 0o600, "uid": 0, "gid": 0,
                                     "mtime_ns": 0, "size": len(data),
                                     "sha256": hashlib.sha256(data).hexdigest()}
                    archive.writestr("config/" + name, data)
                archive.writestr("manifest.json", backup._canonical({"schema": 1, "entries": entries}))
            stream.flush()
            os.fsync(stream.fileno())
        name = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + uuid.uuid4().hex + ".zip"
        target = os.path.join(directory, name)
        rename_noreplace(path, target)
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    return target


def serve(run, read_settings, *, fingerprint=None, sleep=time.sleep, clock=time.monotonic):
    """Bounded scheduling. Failed or ambiguous uploads are re-read before any later write."""
    last = None
    previous = None
    retry = 0
    while True:
        try:
            config = settings(read_settings())
            now = clock()
            current = fingerprint() if config["on_change"] and fingerprint else None
            changed = previous is not None and current != previous
            if now >= retry and (last is None or now - last >= config["interval_minutes"] * 60
                                 or changed):
                run()
                last = clock()
                previous = current
                retry = 0
        except (OSError, ValueError, RuntimeError):
            # Never log exception text, URLs, credentials or configuration.
            retry = clock() + 300
        sleep(60)


def _service_main(root):
    """Load only registered core components; this entry point has no machine commands."""
    import importlib.util
    def load(path, name):
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise RuntimeError("Backup support is unavailable.")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    core = load(os.path.join(root, "bin", "stock-first-bootstrap.py"), "sf_core")
    core.secure_file(os.path.join(root, core.REGISTRY_NAME))
    def registry():
        value = core.load_json_unique(os.path.join(root, core.REGISTRY_NAME))
        core.validate_registry_data(value, root, verify_files=False)
        return value
    def component(relative):
        value = registry()
        entries = [e for e in value["features"][core.CORE_FEATURE_ID]["owned_paths"]
                   if e["path"] == relative]
        core.reject_symlink_components(os.path.join(root, *relative.split("/")))
        if len(entries) != 1 or core._registry_entry(root, relative) != entries[0]:
            raise RuntimeError("Backup support differs from ownership.")
        return load(os.path.join(root, *relative.split("/")), "sf_" + relative.replace("/", "_"))
    recovery = component("scripts/stock-first-recovery.py")
    backup = component("scripts/stock-first-config-backup.py")
    git = component("scripts/stock-first-git-backup.py")
    entware = component("scripts/stock-first-entware.py")
    baseline = component("scripts/integrity/stock-baseline.py")
    def read_settings():
        value = registry()
        if value["features"].get("github-backup", {}).get("transaction_state") != "active":
            raise RuntimeError("Automatic backup is disabled.")
        return connection(root, core, value)[0]
    def fingerprint():
        fd = backup._open_directory(os.path.join(os.path.dirname(root), "printer_data", "config"))
        try:
            inventory, _size = backup._inventory(fd)
            return hashlib.sha256(repr(sorted(inventory.items())).encode()).digest()
        finally:
            os.close(fd)
    def run():
        read_settings()
        _local, result = run_backup(root, core, recovery, backup, git, entware, baseline)
        if result.startswith("remote unavailable"):
            raise RemoteError("Remote backup is unavailable.")
    serve(run, read_settings, fingerprint=fingerprint)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", required=True)
    parser.add_argument("--feature-root", required=True)
    args = parser.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(args.feature_root)))
    if root != "/mnt/UDISK/stock-first-helper":
        raise SystemExit(1)
    _service_main(root)

#!/usr/bin/env python3
"""Pinned fast-forward of the checkout that runs Stock First.

The Git checkout is the runtime. The small durable journal protects its
in-place fast-forward; native files and installed feature data are never Git
targets. Previous commits remain pinned in the private object store.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time

OWNER = b"stock-first-direct-v1\n"


def _write(core, path, value):
    from tempfile import mkstemp
    parent = os.path.dirname(path)
    if os.path.lexists(path):
        core.secure_file(path, 0o600)
    fd, temporary = mkstemp(prefix=".direct-", dir=parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        core._sync_directory(parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _json(core, path, value):
    _write(core, path, core.canonical(value))


@contextlib.contextmanager
def _phase(timings, label):
    """Collect bounded, in-memory timings without changing transaction handling."""
    if timings is None:
        yield
        return
    started = time.perf_counter()
    try:
        yield
    finally:
        timings[label] = timings.get(label, 0.0) + time.perf_counter() - started


class DirectStore:
    def __init__(self, core, updates, root, runtime, *, timings=None):
        self.core, self.updates, self.root = core, updates, root
        self.timings = timings
        self.transport = updates.GitStore(core, root, runtime)
        # Git must durably write its objects, index and references as well.
        command = self.transport._command
        self.transport._command = lambda repo, *args: command(
            repo, "-c", "core.fsync=all", *args)
        self.receipt_path = os.path.join(root, "active.json")
        self.journal = os.path.join(root, "transaction.json")
        self.refresh_path = os.path.join(root, "feature-refresh.json")

    @contextlib.contextmanager
    def lock(self, initialize=False):
        import fcntl
        core, root = self.core, self.root
        core.reject_symlink_components(os.path.dirname(root))
        if not os.path.lexists(root):
            if not initialize:
                raise ValueError("Direct Git setup is required.")
            os.mkdir(root, 0o700)
            core.write_exclusive(os.path.join(root, "owner"), OWNER)
            core._sync_directory(root)
            core._sync_directory(os.path.dirname(root))
        core.reject_symlink_components(root)
        core.secure_directory(root, 0o700)
        owner = os.path.join(root, "owner")
        core.secure_file(owner, 0o600)
        with open(owner, "rb") as stream:
            if stream.read(100) != OWNER:
                raise ValueError("The direct Git directory is not owned by Helper Script.")
        fd = os.open(os.path.join(root, "lock"), os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            core.secure_file(os.path.join(root, "lock"), 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError("Another direct Git operation is running.") from error
            yield
        finally:
            os.close(fd)

    def _read_json(self, path):
        self.core.secure_file(path, 0o600)
        return self.core.load_json_unique(path)

    def receipt(self):
        if not os.path.lexists(self.receipt_path):
            return {"schema": 1, "components": {}, "previous": {}}
        return self._read_json(self.receipt_path)

    def repo(self, component):
        if not re.fullmatch(r"core|[a-z][a-z-]*", component):
            raise ValueError("Invalid Git component.")
        return os.path.join(self.root, component)

    def _prepare_repo(self, component):
        repo = self.repo(component)
        fresh = not os.path.lexists(repo)
        if fresh:
            os.mkdir(repo, 0o700)
            self.transport._init(repo)
            self.core._sync_directory(self.root)
        self.transport._check_repo(repo)
        return repo, fresh

    def _discard_new_empty_repo(self, component, repo):
        """Clean up only a newly created, unpublished Git database."""
        if (not os.path.isdir(repo) or os.path.lexists(self.journal) or
                component in self.receipt()["components"] or set(os.listdir(repo)) != {".git"}):
            return
        self.transport._check_repo(repo)
        for parent, directories, files in os.walk(os.path.join(repo, ".git"), followlinks=False):
            for name in directories + files:
                info = os.lstat(os.path.join(parent, name))
                if (not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)) or
                        info.st_uid != 0 or info.st_gid != 0 or info.st_mode & 0o022):
                    raise ValueError("An unexpected Git database artifact was preserved.")
        shutil.rmtree(repo)
        self.core._sync_directory(self.root)

    def _record(self, component, release, library, repo, *, plan=None):
        git, core = self.transport, self.core
        commit = release["commit"]
        headers = git.core_headers(repo, commit) if component == "core" else None
        manifest = git.manifest(repo, commit, component, library, core, headers=headers)
        if release["manifest"] is None:
            if component != "core" or release["tag"] != "core-v" + manifest["version"]:
                raise ValueError("The pinned Git manifest differs from the approved release.")
        elif manifest != release["manifest"]:
            raise ValueError("The pinned Git manifest differs from the approved release.")
        if plan is None:
            selection = git.select(repo, commit, component, manifest, core)
        else:
            selection, plan["attributes"] = git.select(
                repo, commit, component, manifest, core, with_attributes=True)
            plan["verified_oids"] = set(headers.values()) if headers else set()
        if component == "core":
            boot = "scripts/stock-first-bootstrap.py"
            path = selection[boot]["path"]
            oid = selection[boot]["oid"]
            if headers.get(path) != oid:
                raise ValueError("The Git bootstrap identity changed.")
            size = int(git._run(repo, "cat-file", "-s", oid))
            if not 0 < size <= library.MAX_MANIFEST * 4:
                raise ValueError("The incoming bootstrap exceeds its size limit.")
            data = git._run(repo, "cat-file", "blob", oid)
            if len(data) != size:
                raise ValueError("The incoming bootstrap size changed.")
            mapping, (_, _code, metadata) = library._incoming_bootstrap(
                data, manifest, core, path, direct=True, expected_digest=manifest["files"][boot])
            if (metadata["DIRECT_RECOVERY_PROTOCOL"] != core.DIRECT_RECOVERY_PROTOCOL or
                    metadata["RECOVERY_STORE"] != core.RECOVERY_STORE or
                    tuple(metadata["RECOVERY_SUPPORT"]) != tuple(core.RECOVERY_SUPPORT)):
                raise ValueError("This release requires a separately approved recovery migration.")
            source_targets = mapping.items()
        else:
            inverse = {dst: src for src, dst in core.SOURCE_COMPONENTS.items()}
            source_targets = ((inverse[target], target) for target in manifest["files"])
        files = {}
        for source, target in source_targets:
            expected = manifest["files"][source if component == "core" else target]
            files[target] = {"path": selection[source]["path"], "sha256": expected}
        return {"commit": commit, "version": manifest["version"], "files": files}, selection

    def _allowed(self, component, repo, records):
        """Bound recovery to exact release paths and their approved hashes."""
        allowed = {}
        for record in records:
            if not record:
                continue
            for entry in record["files"].values():
                path = entry["path"]
                if not self.transport._safe_source(path):
                    raise ValueError("An unsafe Git recovery path was found.")
                allowed.setdefault(path, set()).add(entry["sha256"])
            name = "manifests/releases/" + component + ".json"
            data = self.transport._run(repo, "show", record["commit"] + ":" + name)
            allowed.setdefault(name, set()).add(hashlib.sha256(data).hexdigest())
        return allowed

    def _inspect(self, repo, allowed, *, require=None):
        """Reject unknown files, links and changes before any Git reset."""
        core = self.core
        core.reject_symlink_components(repo)
        core.secure_directory(repo, 0o700)
        seen = set()
        allowed_dirs = {os.path.dirname(path) for path in allowed}
        for directory in tuple(allowed_dirs):
            while directory:
                directory = os.path.dirname(directory)
                allowed_dirs.add(directory)
        for parent, directories, names in os.walk(repo, followlinks=False):
            if parent == repo:
                directories[:] = [d for d in directories if d != ".git"]
            for directory in directories:
                child = os.path.join(parent, directory)
                relative = os.path.relpath(child, repo).replace(os.sep, "/")
                info = os.lstat(child)
                if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                        info.st_mode & 0o022 or relative not in allowed_dirs):
                    raise ValueError("Unexpected directory in the Git checkout.")
            for name in names:
                path = os.path.join(parent, name)
                relative = os.path.relpath(path, repo).replace(os.sep, "/")
                if relative not in allowed:
                    raise ValueError("Unexpected file in the Git checkout: " + relative)
                core.secure_file(path, None)
                digest = core.sha256_file(path)
                if digest not in allowed[relative]:
                    raise ValueError("An unrecognized Git checkout file was preserved: " + relative)
                seen.add((relative, digest))
        if require:
            for entry in require["files"].values():
                if (entry["path"], entry["sha256"]) not in seen:
                    raise ValueError("The selected Git checkout is incomplete.")

    def _sync_changes(self, repo, before, after):
        """Synchronize only changed worktree files and their parent directories."""
        old = {e["path"]: e["sha256"] for e in (before or {}).get("files", {}).values()}
        new = {e["path"]: e["sha256"] for e in (after or {}).get("files", {}).values()}
        dirs = {repo}
        for relative in set(old) | set(new):
            if old.get(relative) == new.get(relative):
                continue
            path = os.path.join(repo, *relative.split("/"))
            if relative in new:
                self.core.secure_file(path, None)
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            parent = os.path.dirname(path)
            while parent.startswith(repo + os.sep) or parent == repo:
                if os.path.isdir(parent):
                    dirs.add(parent)
                if parent == repo:
                    break
                parent = os.path.dirname(parent)
        manifest = os.path.join(repo, "manifests", "releases",
                                ("core" if "bin/stock-first-bootstrap.py" in new else
                                 os.path.basename(repo)) + ".json")
        if os.path.isfile(manifest):
            self.core.secure_file(manifest, None)
            fd = os.open(manifest, os.O_RDONLY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
            dirs.update((os.path.dirname(manifest), os.path.dirname(os.path.dirname(manifest))))
        for directory in sorted(dirs, key=len, reverse=True):
            self.core._sync_directory(directory)

    def _clear_interrupted_git_locks(self, repo):
        """Remove only stale locks created by the journaled Git publication."""
        locks = [os.path.join(repo, ".git", name) for name in
                 ("index.lock", "HEAD.lock", "refs/stock-first/verified.lock")]
        locks = [path for path in locks if os.path.lexists(path)]
        if not locks:
            return
        identities = {}
        for path in locks:
            self.core.reject_symlink_components(path)
            self.core.secure_file(path, None)
            info = os.lstat(path)
            identities[(info.st_dev, info.st_ino)] = path
        # A Git child can outlive the controller. Never remove a lock while
        # another Git process or an open descriptor can still be using it.
        for pid in os.listdir("/proc"):
            if not pid.isdigit():
                continue
            proc = os.path.join("/proc", pid)
            try:
                cwd = os.readlink(os.path.join(proc, "cwd"))
                executable = os.path.basename(os.readlink(os.path.join(proc, "exe")))
                if executable.startswith("git") and (cwd == repo or cwd.startswith(repo + os.sep)):
                    raise ValueError("A Git process is still using the checkout.")
                for descriptor in os.listdir(os.path.join(proc, "fd")):
                    info = os.stat(os.path.join(proc, "fd", descriptor))
                    if (info.st_dev, info.st_ino) in identities:
                        raise ValueError("A Git lock is still in use.")
            except (FileNotFoundError, ProcessLookupError):
                continue
        for identity, path in identities.items():
            info = os.lstat(path)
            if (info.st_dev, info.st_ino) != identity:
                raise ValueError("An interrupted Git lock changed.")
            os.unlink(path)
            self.core._sync_directory(os.path.dirname(path))

    def _restore(self, transaction):
        component = transaction["component"]
        repo = self.repo(component)
        git = self.transport
        git._check_repo(repo)
        before, after = transaction["before"], transaction["after"]
        allowed = self._allowed(component, repo, (before, after))
        self._inspect(repo, allowed)
        self._clear_interrupted_git_locks(repo)
        receipt = self.receipt()
        current = receipt["components"].get(component)
        if current == after:
            self._inspect(repo, allowed, require=after)
        elif current == before:
            # A failed first checkout can safely finish the approved revision.
            target = before or after
            paths = {e["path"] for e in target["files"].values()}
            paths.add("manifests/releases/" + component + ".json")
            tree = git._tree(repo, target["commit"], paths)
            if set(tree) != paths:
                raise ValueError("The recovery revision is incomplete.")
            git._ensure_blobs(repo, set(tree.values()))
            sparse = os.path.join(repo, ".git", "info", "sparse-checkout")
            self.updates._private_write(self.core, sparse,
                "".join("/" + p + "\n" for p in sorted(paths)).encode("ascii"))
            git._run(repo, "reset", "--hard", target["commit"])
            self._inspect(repo, self._allowed(component, repo, (target,)), require=target)
            self._sync_changes(repo, after if before else None, target)
            if not before:
                receipt["components"][component] = after
                _json(self.core, self.receipt_path, receipt)
        else:
            raise ValueError("The direct Git receipt conflicts with its transaction.")
        selected = receipt["components"].get(component)
        git._run(repo, "update-ref", "refs/stock-first/verified", selected["commit"])
        os.unlink(self.journal)
        self.core._sync_directory(self.root)

    def resume(self, library):
        if not os.path.lexists(self.journal):
            raise ValueError("No direct Git transaction is pending.")
        transaction = self._read_json(self.journal)
        if (not isinstance(transaction, dict) or set(transaction) != {"schema", "component", "before", "after"}
                or transaction["schema"] != 1):
            raise ValueError("The direct Git transaction is invalid.")
        component = transaction["component"]
        if component != "core" and component not in library.MODULES:
            raise ValueError("The pending Git component is invalid.")
        repo = self.repo(component)
        self.transport._check_repo(repo)
        for record in (transaction["before"], transaction["after"]):
            if not record:
                continue
            commit = record.get("commit")
            if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
                raise ValueError("The pending Git revision is invalid.")
            manifest = self.transport.manifest(repo, commit, component, library, self.core)
            expected, _selection = self._record(component, {"commit": commit, "manifest": manifest},
                                                library, repo)
            if record != expected:
                raise ValueError("The pending Git revision differs from its release.")
        self._restore(transaction)

    def initialize_feature(self, component, library, app_root):
        """Pin the exact existing feature source as the first rollback revision."""
        receipt = self.receipt()
        core_record = receipt["components"]["core"]
        repo, fresh = self._prepare_repo(component)
        if not fresh:
            raise ValueError("An unregistered feature checkout was preserved for review.")
        try:
            return self._initialize_feature(component, library, app_root, core_record, repo)
        except BaseException:
            self._discard_new_empty_repo(component, repo)
            raise

    def _initialize_feature(self, component, library, app_root, core_record, repo):
        git = self.transport
        git._fetch(repo, core_record["commit"], initial=True)
        manifest = git.manifest(repo, core_record["commit"], component, library, self.core)
        registry_path = os.path.join(app_root, self.core.REGISTRY_NAME)
        self.core.secure_file(registry_path, 0o600)
        registry = self.core.load_json_unique(registry_path)
        self.core.validate_registry_data(registry, app_root, verify_files=False)
        module = registry["features"].get("module-" + component)
        if module:
            if not self.updates._matches_installed(manifest, component, self.core, registry):
                raise ValueError("The installed feature differs from the bundled Git baseline.")
            entries = {item["path"]: item for item in module["owned_paths"]}
            with self.core._OwnedTreeReader(app_root) as reader:
                for target, digest in manifest["files"].items():
                    entry = entries["features/module-" + component + "/files/" + target]
                    reader.read(entry["path"], entry["mode"], digest)
        else:
            for target, digest in manifest["files"].items():
                entry = core_record["files"].get(target)
                if not entry or entry["sha256"] != digest:
                    raise ValueError("The bundled Git baseline differs from the installed feature source.")
                path = os.path.join(self.repo("core"), *entry["path"].split("/"))
                self.core.reject_symlink_components(path)
                self.core.secure_file(path, None)
                if self.core.sha256_file(path) != digest:
                    raise ValueError("The installed feature source changed.")
        return self.activate(component, {"commit": core_record["commit"], "manifest": manifest},
                             library, prepared_empty=True)

    def activate(self, component, release, library, *, migrate=False, prepared_empty=False):
        repo = self.repo(component)
        fresh = not os.path.lexists(repo)
        try:
            return self._activate(component, release, library, migrate=migrate, prepared_empty=prepared_empty)
        except BaseException:
            if fresh:
                self._discard_new_empty_repo(component, repo)
            raise

    def _activate(self, component, release, library, *, migrate=False, prepared_empty=False):
        if os.path.lexists(self.journal):
            raise ValueError("Resume the pending direct Git transaction first.")
        receipt = self.receipt()
        before = receipt["components"].get(component)
        if component == "core" and not before and not migrate:
            raise ValueError("Complete the one-time direct Git setup first.")
        with _phase(self.timings, "Checkout precheck"):
            repo, fresh = self._prepare_repo(component)
        git = self.transport
        if prepared_empty:
            if (fresh or before or set(os.listdir(repo)) != {".git"} or
                    git._run(repo, "rev-parse", "--verify", "HEAD", check=False) is not None):
                raise ValueError("The prepared feature checkout is not empty.")
            fresh = True
        with _phase(self.timings, "Checkout precheck"):
            if not fresh and git._run(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignored"):
                raise ValueError("The Git checkout has unexpected changes.")
        with _phase(self.timings, "Git fetch"):
            git._fetch(repo, release["commit"], initial=fresh)
        plan = {}
        with _phase(self.timings, "Release verification"):
            after, selection = self._record(component, release, library, repo, plan=plan)
        if before:
            stable = ("bin/stock-first-direct-launch.py", "bin/stock-first-start.sh",
                      "bin/stock-first-menu.sh")
            if component == "core" and any(before["files"].get(path) != after["files"].get(path)
                                            for path in stable):
                raise ValueError("The stable Git launchers require a separate guarded migration.")
            if before["commit"] == after["commit"]:
                return False
            if git._run(repo, "merge-base", "--is-ancestor", before["commit"],
                        after["commit"], check=False) is None:
                raise ValueError("The release is not a fast-forward of the active component.")
        if not fresh and not before:
            raise ValueError("An unregistered Git checkout was preserved for review.")
        transaction = {"schema": 1, "component": component, "before": before, "after": after}
        _json(self.core, self.journal, transaction)
        try:
            # Git changes only the paths needed to fast-forward this checkout.
            with _phase(self.timings, "Git objects and checkout"):
                git.checkout(repo, after["commit"], selection, component, initial=fresh, **plan)
            with _phase(self.timings, "Storage synchronization"):
                self._sync_changes(repo, before, after)
            with _phase(self.timings, "Changed files and receipt"):
                old_files = {(entry["path"], entry["sha256"]) for entry in
                             (before or {}).get("files", {}).values()}
                for entry in after["files"].values():
                    if (entry["path"], entry["sha256"]) in old_files:
                        continue
                    path = os.path.join(repo, *entry["path"].split("/"))
                    self.core.reject_symlink_components(path)
                    self.core.secure_file(path, None)
                    if self.core.sha256_file(path) != entry["sha256"]:
                        raise ValueError("A changed Git component failed verification.")
                git._run(repo, "update-ref", "refs/stock-first/verified", after["commit"])
                if before:
                    receipt["previous"][component] = before
                receipt["components"][component] = after
                _json(self.core, self.receipt_path, receipt)
                os.unlink(self.journal)
                self.core._sync_directory(self.root)
        except BaseException:
            # Preserve the journal if the checkout cannot be proven safe.
            self._restore(transaction)
            raise
        return True

    def rollback(self, component):
        if os.path.lexists(self.journal):
            raise ValueError("Resume the pending direct Git transaction first.")
        receipt = self.receipt()
        before, after = receipt["components"].get(component), receipt["previous"].get(component)
        if not before or not after:
            raise ValueError("No previous verified Git revision is available.")
        repo = self.repo(component)
        self.transport._check_repo(repo)
        self._inspect(repo, self._allowed(component, repo, (before,)), require=before)
        transaction = {"schema": 1, "component": component, "before": before, "after": after}
        _json(self.core, self.journal, transaction)
        try:
            paths = {e["path"] for e in after["files"].values()}
            paths.add("manifests/releases/" + component + ".json")
            self.updates._private_write(self.core, os.path.join(repo, ".git", "info", "sparse-checkout"),
                "".join("/" + p + "\n" for p in sorted(paths)).encode("ascii"))
            self.transport._run(repo, "reset", "--hard", after["commit"])
            self._inspect(repo, self._allowed(component, repo, (after,)), require=after)
            self._sync_changes(repo, before, after)
            self.transport._run(repo, "update-ref", "refs/stock-first/verified", after["commit"])
            receipt["components"][component], receipt["previous"][component] = after, before
            _json(self.core, self.receipt_path, receipt)
            os.unlink(self.journal)
            self.core._sync_directory(self.root)
        except BaseException:
            self._restore(transaction)
            raise
        return True


NATIVE_BOUNDARY = (
    "/usr/share/klipper/klippy/klippy.py",
    "/usr/share/klipper/klippy/extras/virtual_sdcard.py",
    "/usr/share/moonraker/moonraker.py",
)


def _native_file_stamp(info):
    # A missing nanosecond timestamp prevents reuse on this filesystem.
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    values = tuple(getattr(info, field, None) for field in fields)
    return values if all(value is not None for value in values) and info.st_ino else None


def _native_mount(fd):
    """Identify the live mount, or decline reuse when Linux cannot identify it."""
    try:
        namespace = os.stat("/proc/self/ns/mnt")
        with open("/proc/self/fdinfo/" + str(fd), "rb") as stream:
            lines = stream.read(4096).splitlines()
        ids = [line.split()[1] for line in lines if line.startswith(b"mnt_id:")]
        if len(ids) == 1 and ids[0].isdigit():
            return namespace.st_dev, namespace.st_ino, int(ids[0])
    except (OSError, IndexError, ValueError):
        pass
    return None


def _native_digest(fd):
    digest = hashlib.sha256()
    with os.fdopen(fd, "rb", closefd=False) as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _native_file_metadata(path, checker, evidence):
    """Verify live file identity; reuse a hash only inside this transaction."""
    checker.check_parents(path)
    # Do not block if the path is replaced with a FIFO before open.
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("A protected native execution path is not a regular file: " + path)
        stamp, mount = _native_file_stamp(info), _native_mount(fd)
        if stamp is None or _native_file_stamp(os.lstat(path)) != stamp:
            # Missing identity cannot establish that the descriptor is the path.
            raise ValueError("A protected native execution file cannot be identified: " + path)
        prior = evidence.get(path)
        if mount is not None and prior and prior[:2] == (stamp, mount):
            checksum = prior[2]
        else:
            checksum = _native_digest(fd)
        if (_native_file_stamp(os.fstat(fd)) != stamp or
                _native_file_stamp(os.lstat(path)) != stamp or _native_mount(fd) != mount):
            raise ValueError("A protected native execution file changed during verification: " + path)
        checker.check_parents(path)
        return ({"type": "file", "mode": stat.S_IMODE(info.st_mode), "uid": info.st_uid,
                 "gid": info.st_gid, "sha256": checksum}, (stamp, mount, checksum))
    finally:
        os.close(fd)


def native_boundary(core, app_root, expected=None, *, with_identity=False, evidence=None):
    """Verify the exact native execution boundary against the approved reference."""
    if with_identity and expected is not None:
        raise ValueError("An approved reference is required for firmware identity.")
    relative = "scripts/integrity/stock-integrity-check.py"
    registry = core.load_json_unique(os.path.join(app_root, core.REGISTRY_NAME))
    core.validate_registry_data(registry, app_root, verify_files=False)
    entries = [e for e in registry["features"][core.CORE_FEATURE_ID]["owned_paths"]
               if e["path"] == relative]
    if len(entries) != 1 or core._registry_entry(app_root, relative) != entries[0]:
        raise ValueError("The installed native verifier differs from its ownership record.")
    checker = core._import_module(os.path.join(app_root, *relative.split("/")),
                                  "stock_first_direct_native_checker")
    if expected is None:
        reference = os.path.join(app_root, *core.APPROVED_DIR.split("/"))
        for name in core.REFERENCE_FILES[:2]:
            core.secure_file(os.path.join(reference, name))
        baseline = checker.approved_baseline(*(os.path.join(reference, name)
                                              for name in core.REFERENCE_FILES[:2]))
        if with_identity:
            approved = core._approved_identity_from_data(baseline)
        expected = {path: baseline["firmware"].get(path) for path in NATIVE_BOUNDARY}
        if any(not entry or entry.get("type") != "file" for entry in expected.values()):
            raise ValueError("The approved native execution boundary is incomplete.")
    for path, entry in expected.items():
        if evidence is None:
            actual = checker.metadata(path)
        else:
            actual, proof = _native_file_metadata(path, checker, evidence)
        if actual != entry:
            raise ValueError("A protected native execution file differs from its reference: " + path)
        if evidence is not None and proof[1] is not None:
            evidence[path] = proof
    if with_identity:
        return expected, approved
    return expected


def safety_gate(core, recovery, app_root, *, evidence=None):
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        raise ValueError("Direct Git updates require root.")
    udisk = os.path.dirname(app_root)
    pending = (core.CORE_UPDATE_JOURNAL, core.FEATURE_UPDATE_JOURNAL,
               ".stock-first-feature-lifecycle.json", core.PROCD_STATE_JOURNAL,
               ".stock-first-camera-nginx-transaction.json",
               ".stock-first-camera-webcam-transaction.json", ".stock-first-recovery.json",
               ".stock-first-config-restore-transaction.json")
    if any(os.path.lexists(os.path.join(udisk, p)) for p in pending):
        raise ValueError("Resume the pending transaction from independent recovery first.")
    safe, reason = recovery.evaluate_static_uninstall_status(recovery.query_klipper_status())
    if not safe:
        raise ValueError(reason)
    boundary, approved = native_boundary(core, app_root, with_identity=True, evidence=evidence)
    identity = core._live_firmware_identity(app_root, "/", protected_only=True)
    if identity["build_fingerprint"] != approved["build_fingerprint"]:
        raise ValueError("The native firmware identity differs from the approved reference.")
    core._verified_supported_environment(identity, "/")
    return boundary


def migrate(core, updates, library, recovery, app_root, registry, runtime, release):
    if release["manifest"]["version"] != core.APP_VERSION or not updates._matches_installed(
            release["manifest"], "core", core, registry):
        raise ValueError("The installed core does not match the migration release.")
    root = os.path.join(os.path.dirname(app_root), ".stock-first-direct")
    store = DirectStore(core, updates, root, runtime)
    with core.operation_lock(os.path.dirname(app_root)), store.lock(initialize=True):
        boundary = safety_gate(core, recovery, app_root)
        result = store.activate("core", release, library, migrate=True)
        try:
            native_boundary(core, app_root, boundary)
        except BaseException:
            # The original installed launcher remains available. Keep the Git
            # database for review without selecting it after a failed gate.
            if result and not os.path.lexists(store.journal):
                os.unlink(store.receipt_path)
                core._sync_directory(root)
            raise
        return result


def update(core, updates, library, recovery, app_root, runtime, component, release,
           rollback=False, refresh=False, was_active=False, timings=None, progress=None):
    checkpoint = getattr(progress, "operation_checkpoint", lambda *_args: None)
    root = os.path.join(os.path.dirname(app_root), ".stock-first-direct")
    store = DirectStore(core, updates, root, runtime, timings=timings)
    with core.operation_lock(os.path.dirname(app_root)), store.lock():
        # This evidence never leaves the locked transaction. Both checks open
        # each live native file and validate its descriptor and mount identity.
        evidence = {}
        with _phase(timings, "Live native pre-check"):
            boundary = safety_gate(core, recovery, app_root, evidence=evidence)
        if os.path.lexists(store.refresh_path):
            raise ValueError("Finish the pending feature runtime refresh first.")
        if not rollback and component != "core" and component not in store.receipt()["components"]:
            store.initialize_feature(component, library, app_root)
        if refresh:
            receipt = store.receipt()
            record = (receipt["previous"].get(component) if rollback else
                      {"commit": release["commit"]})
            if not record:
                raise ValueError("No previous feature revision is available.")
            _json(core, store.refresh_path, {"schema": 1, "component": component,
                                            "commit": record["commit"], "was_active": was_active})
        checkpoint(1, "Live safety and ownership checks passed")
        try:
            result = store.rollback(component) if rollback else store.activate(component, release, library)
            if result:
                checkpoint(2, "Selected Git revision published")
                loader = sys.modules.get("stock_first_direct_loader")
                if loader:
                    loader._selection = None
                try:
                    with _phase(timings, "Live native post-check"):
                        native_boundary(core, app_root, boundary, evidence=evidence)
                    checkpoint(3, "Native protection verified")
                except BaseException:
                    store.rollback(component)
                    if loader:
                        loader._selection = None
                    raise
        except BaseException:
            selected = store.receipt()["components"].get(component)
            if (refresh and not os.path.lexists(store.journal) and
                    (not selected or selected["commit"] != record["commit"])):
                os.unlink(store.refresh_path)
                core._sync_directory(root)
            raise
        if refresh and not result:
            os.unlink(store.refresh_path)
            core._sync_directory(root)
        return result


@contextlib.contextmanager
def refresh_lock(core, root):
    """Serialize the existing feature lifecycle with its selected Git revision."""
    import fcntl
    path = os.path.join(root, "refresh.lock")
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        core.secure_file(path, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("A feature runtime refresh is already running.") from error
        yield
    finally:
        os.close(fd)


def pending_refresh(core, root):
    path = os.path.join(root, "feature-refresh.json")
    if not os.path.lexists(path):
        return None
    core.secure_file(path, 0o600)
    value = core.load_json_unique(path)
    if (not isinstance(value, dict) or set(value) != {"schema", "component", "commit", "was_active"} or
            value["schema"] != 1 or not re.fullmatch(r"[a-z][a-z-]*", value["component"]) or
            not re.fullmatch(r"[0-9a-f]{40}", value["commit"]) or type(value["was_active"]) is not bool):
        raise ValueError("The pending feature refresh is invalid.")
    return value


def finish_refresh(core, root, component, commit):
    pending = pending_refresh(core, root)
    if not pending or pending["component"] != component or pending["commit"] != commit:
        raise ValueError("The feature refresh identity changed.")
    os.unlink(os.path.join(root, "feature-refresh.json"))
    core._sync_directory(root)

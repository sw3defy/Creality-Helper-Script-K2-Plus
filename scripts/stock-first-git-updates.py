#!/usr/bin/env python3
"""Pinned Git fetch/fast-forward updates for isolated Helper Script checkouts.

Git never operates on the running installation, native files, or user data.
The existing ownership transaction publishes verified changed components.
"""
import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import types

URL = "https://github.com/sw3defy/Creality-Helper-Script-K2-Plus.git"
MARKER = b"stock-first-git-checkouts-v1\n"
CONFIG = b"[core]\n\trepositoryformatversion = 0\n\tfilemode = false\n\tbare = false\n\tlogallrefupdates = true\n\tsparsecheckout = true\n\tsparsecheckoutcone = false\n\tautocrlf = false\n"
INSTALLED_REF = "refs/stock-first/installed"
MAX_BLOB = 64 * 1024 * 1024
CONTROL = frozenset(("bin/stock-first-bootstrap.py", "scripts/stock-first-core-components.py",
    "scripts/stock-first-reference.py", "scripts/integrity/stock-baseline.py",
    "scripts/integrity/stock-integrity-check.py"))


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _private_write(core, path, data):
    """Replace only a known private metadata file, durably."""
    parent = os.path.dirname(path)
    core.reject_symlink_components(parent)
    core.secure_directory(parent, 0o700)
    if os.path.lexists(path):
        core.secure_file(path, 0o600)
    fd, temporary = tempfile.mkstemp(prefix=".stock-first-", dir=parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        core._sync_directory(parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def _load_owned(core, install, registry, target):
    entries = {e["path"]: e for e in registry["features"][core.CORE_FEATURE_ID]["owned_paths"]}
    if target not in entries:
        raise ValueError("The required core component is not registered.")
    entry = entries[target]
    with core._OwnedTreeReader(install) as reader:
        _, data = reader.read(target, entry["mode"], entry["sha256"], capture=True)
    module = types.ModuleType("stock_first_" + target.replace("/", "_").replace("-", "_"))
    module.__file__ = os.path.join(install, target)
    exec(compile(data, module.__file__, "exec", dont_inherit=True), module.__dict__)
    return module


class GitStore:
    """One private sparse checkout per component; no native paths are Git targets."""
    def __init__(self, core, root, runtime, *, url=URL, protocol="https"):
        self.core, self.root, self.runtime = core, os.path.abspath(root), runtime
        # Local transport is injectable only for isolated offline fixtures.
        self.url, self.protocol = url, protocol
        if (url != URL or protocol != "https") and not (
                protocol == "file" and url.startswith("file:///") and "\n" not in url):
            raise ValueError("Unapproved Git repository.")

    def _config(self):
        return (CONFIG + ('[remote "origin"]\n\turl = ' + self.url +
                '\n\tpromisor = true\n\tpartialclonefilter = blob:none\n').encode("utf-8"))

    def _root(self):
        core = self.core
        core.reject_symlink_components(os.path.dirname(self.root))
        if not os.path.lexists(self.root):
            os.mkdir(self.root, 0o700)
            core.write_exclusive(os.path.join(self.root, "owner"), MARKER)
            core._sync_directory(self.root)
            core._sync_directory(os.path.dirname(self.root))
        core.reject_symlink_components(self.root)
        core.secure_directory(self.root, 0o700)
        path = os.path.join(self.root, "owner")
        core.secure_file(path, 0o600)
        with open(path, "rb") as stream:
            if stream.read(len(MARKER) + 1) != MARKER:
                raise ValueError("The Git checkout directory is not owned by Helper Script.")

    @contextlib.contextmanager
    def lock(self):
        import fcntl
        self._root()
        path = os.path.join(self.root, "lock")
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            self.core.secure_file(path, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise ValueError("Another Git update is running.") from error
            yield
        finally:
            os.close(fd)

    def _env(self):
        env = {"PATH": os.path.dirname(self.runtime["git"]) + ":/usr/bin:/bin",
               "HOME": self.root, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
               "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1",
               "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": self.protocol,
               "GIT_EXEC_PATH": self.runtime["exec_path"], "GIT_PROTOCOL_FROM_USER": "0",
               "PYTHONDONTWRITEBYTECODE": "1"}
        if self.runtime.get("ca"):
            env["GIT_SSL_CAINFO"] = self.runtime["ca"]
        return env

    def _command(self, repo, *args):
        return [self.runtime["git"], "-c", "core.hooksPath=/dev/null",
                "-c", "core.fsmonitor=false", "-c", "gc.auto=0",
                "-c", "maintenance.auto=false", "-c", "http.sslVerify=true",
                "-c", "http.followRedirects=false", "-c", "credential.helper=",
                "-c", "fetch.fsckObjects=true", "-C", repo, *args]

    def _run(self, repo, *args, check=True, input_data=None):
        mask = os.umask(0o077)
        try:
            try:
                options = ({"stdin": subprocess.DEVNULL} if input_data is None else {"input": input_data})
                result = subprocess.run(self._command(repo, *args), env=self._env(), **options,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, check=False)
            except subprocess.TimeoutExpired as error:
                raise ValueError("The Git operation timed out.") from error
        finally:
            os.umask(mask)
        command = args[2] if args[0] == "-c" else args[0]
        if command == "fetch" and b"filtering not recognized" in result.stderr:
            raise ValueError("The Git server does not support filtered downloads.")
        if check and result.returncode:
            raise ValueError("Git {} failed; the installed component was not changed.".format(command))
        return result.stdout if result.returncode == 0 else None

    def _check_repo(self, repo):
        core = self.core
        core.reject_symlink_components(repo)
        core.secure_directory(repo, 0o700)
        git = os.path.join(repo, ".git")
        core.reject_symlink_components(git)
        core.secure_directory(git, 0o700)
        config = os.path.join(git, "config")
        core.secure_file(config, 0o600)
        with open(config, "rb") as stream:
            if stream.read(len(self._config()) + 1) != self._config():
                raise ValueError("The private Git configuration changed.")
        for path in ("commondir", "config.worktree", "info/attributes", "info/grafts",
                     "objects/info/alternates", "objects/info/http-alternates", "refs/replace"):
            if os.path.lexists(os.path.join(git, path)):
                raise ValueError("Unexpected Git repository redirection.")
        sparse = os.path.join(git, "info", "sparse-checkout")
        core.reject_symlink_components(sparse)
        core.secure_file(sparse, 0o600)
        with open(sparse, "r", encoding="ascii") as stream:
            for line in stream:
                path = line.rstrip("\n")
                if not path.startswith("/") or not self._safe_source(path[1:]):
                    raise ValueError("The private Git sparse paths changed.")

    @staticmethod
    def _safe_source(path):
        if re.fullmatch(r"manifests/releases/(core|[a-z][a-z-]*)\.json", path):
            return True
        return (isinstance(path, str) and len(path) <= 260 and
                path.startswith(("scripts/", "features/", "tools/", "moonraker-candidate/",
                                 "core/legacy/")) and
                all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in (".", "..")
                    for part in path.split("/")))

    def _init(self, repo):
        self._run(repo, "init", "-q", "--template=")
        git = os.path.join(repo, ".git")
        os.makedirs(os.path.join(git, "info"), mode=0o700, exist_ok=True)
        _private_write(self.core, os.path.join(git, "config"), self._config())
        _private_write(self.core, os.path.join(git, "info", "sparse-checkout"), b"")
        self._check_repo(repo)

    def _fetch(self, repo, commit, *, initial=False):
        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            raise ValueError("Invalid pinned Git commit.")
        ref = "refs/stock-first/releases/" + commit
        args = ["fetch", "--quiet", "--no-tags", "--no-recurse-submodules", "--filter=blob:none"]
        if initial:
            args.append("--depth=1")
        self._run(repo, *args, "origin", commit + ":" + ref)
        actual = self._run(repo, "rev-parse", "--verify", ref + "^{commit}").decode().strip()
        if actual != commit:
            raise ValueError("Git fetched a different commit.")

    def manifest(self, repo, commit, component, modular, core):
        path = "manifests/releases/" + component + ".json"
        tree = self._tree(repo, commit, {path})
        if path not in tree:
            raise ValueError("The Git release manifest is missing.")
        self._ensure_blobs(repo, {tree[path]})
        size = int(self._run(repo, "cat-file", "-s", commit + ":" + path))
        if not 0 < size <= modular.MAX_MANIFEST:
            raise ValueError("The Git release manifest exceeds its limit.")
        raw = self._run(repo, "show", commit + ":" + path)
        if len(raw) != size:
            raise ValueError("The Git release manifest changed.")
        return modular.validate_manifest(modular.decode(raw), component, core)

    def _tree(self, repo, commit, paths):
        raw = self._run(repo, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *sorted(paths))
        result = {}
        for record in raw.split(b"\0"):
            if not record:
                continue
            meta, name = record.split(b"\t", 1)
            mode, kind, oid = meta.decode("ascii").split()
            name = name.decode("ascii")
            if name not in paths or mode not in ("100644", "100755") or kind != "blob":
                raise ValueError("The release contains an unsafe Git path.")
            if not re.fullmatch(r"[0-9a-f]{40}", oid):
                raise ValueError("Invalid Git object identity.")
            result[name] = oid
        return result

    def _hash_blobs(self, repo, oids):
        """Hash Git objects in one streaming process, without retaining payloads."""
        if not oids:
            return {}
        self._ensure_blobs(repo, oids)
        proc = subprocess.Popen(self._command(repo, "cat-file", "--batch"), env=self._env(),
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL)
        result = {}
        try:
            for oid in sorted(oids):
                proc.stdin.write((oid + "\n").encode())
                proc.stdin.flush()
                header = proc.stdout.readline(128).decode("ascii").strip().split()
                if len(header) != 3 or header[:2] != [oid, "blob"]:
                    raise ValueError("Invalid Git blob.")
                remaining = int(header[2])
                if not 0 <= remaining <= MAX_BLOB:
                    raise ValueError("Git blob exceeds the component limit.")
                digest = hashlib.sha256()
                while remaining:
                    block = proc.stdout.read(min(65536, remaining))
                    if not block:
                        raise ValueError("Incomplete Git blob.")
                    digest.update(block)
                    remaining -= len(block)
                if proc.stdout.read(1) != b"\n":
                    raise ValueError("Invalid Git batch response.")
                result[oid] = digest.hexdigest()
            proc.stdin.close()
            if proc.wait(timeout=10):
                raise ValueError("Git object verification failed.")
            return result
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            proc.stdout.close()
            if not proc.stdin.closed:
                proc.stdin.close()

    def _ensure_blobs(self, repo, oids):
        """Fetch selected missing objects in one Git request, with no lazy fetches."""
        if not oids:
            return
        data = "".join(oid + "\n" for oid in sorted(oids)).encode("ascii")
        lines = self._run(repo, "cat-file", "--batch-check", input_data=data).decode("ascii").splitlines()
        missing = []
        if len(lines) != len(oids):
            raise ValueError("Invalid Git object inventory.")
        for line in lines:
            fields = line.split()
            if len(fields) == 2 and fields[1] == "missing":
                missing.append(fields[0])
            elif len(fields) != 3 or fields[1] != "blob":
                raise ValueError("Invalid Git blob inventory.")
        if missing:
            # Negotiating from the containing commit can incorrectly mark an
            # explicitly requested promised blob as already present.
            self._run(repo, "-c", "fetch.negotiationAlgorithm=noop", "fetch",
                "--quiet", "--no-tags", "--no-write-fetch-head",
                "--no-recurse-submodules", "--filter=blob:none", "--stdin", "origin",
                input_data=("".join(oid + "\n" for oid in missing)).encode("ascii"))

    def select(self, repo, commit, component, manifest, core, *, install=None, registry=None):
        if component == "core":
            sources = set(manifest["files"]) - {"development-install.sh"}
        else:
            inverse = {v: k for k, v in core.SOURCE_COMPONENTS.items()}
            if not set(manifest["files"]).issubset(inverse):
                raise ValueError("The feature requires a newer core layout.")
            sources = {inverse[path] for path in manifest["files"]}
        if any(not self._safe_source(s) for s in sources):
            raise ValueError("Unsafe release source path.")
        candidates = sources | {"core/legacy/" + s for s in sources}
        tree = self._tree(repo, commit, candidates)
        cache_path = os.path.join(repo, ".git", "stock-first-selection.json")
        cached = {}
        if os.path.lexists(cache_path):
            self.core.secure_file(cache_path, 0o600)
            with open(cache_path, "rb") as stream:
                cached = json.loads(stream.read(1024 * 1024), object_pairs_hook=self.core._unique_json_object)
        known = {(v["path"], v["oid"]): v["sha256"] for v in cached.get("files", {}).values()
                 if isinstance(v, dict) and set(v) == {"path", "oid", "sha256"}}
        chosen = {}
        for source in sorted(sources):
            expected = manifest["files"][source if component == "core"
                                         else core.SOURCE_COMPONENTS[source]]
            # The core release builder uses the frozen copy when present.
            # Feature releases always use the current source.
            legacy = "core/legacy/" + source
            path = legacy if component == "core" and legacy in tree else source
            oid = tree.get(path)
            if not oid:
                raise ValueError("Git source differs from the release manifest: " + source)
            chosen[source] = {"path": path, "oid": oid, "sha256": expected}
        if install and registry:
            known.update(self._seed_owned(repo, chosen, component, core, install, registry))
        needed = {v["oid"] for v in chosen.values() if (v["path"], v["oid"]) not in known}
        hashes = self._hash_blobs(repo, needed)
        for source, item in chosen.items():
            observed = known.get((item["path"], item["oid"]), hashes.get(item["oid"]))
            if observed != item["sha256"]:
                raise ValueError("Git source differs from the release manifest: " + source)
        _private_write(self.core, cache_path, (json.dumps({"commit": commit, "files": chosen},
            sort_keys=True, separators=(",", ":")) + "\n").encode())
        return chosen

    def _seed_owned(self, repo, selection, component, core, install, registry):
        """Reuse verified installed bytes when first creating a private checkout.

        Git object identities are checked as well as the release SHA-256. No
        native paths or user files are read, and only release-owned blobs enter
        the private object store.
        """
        features = registry["features"]
        core_entries = {e["path"]: e for e in features[core.CORE_FEATURE_ID]["owned_paths"]}
        module = features.get("module-" + component, {}) if component != "core" else {}
        module_entries = {e["path"]: e for e in module.get("owned_paths", [])}
        verified = {}
        proc = subprocess.Popen(self._command(repo, "fast-import", "--quiet", "--done"),
            env=self._env(), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
        try:
            with core._OwnedTreeReader(install) as reader:
                for source, item in selection.items():
                    target = core.SOURCE_COMPONENTS[source]
                    path = ("features/module-" + component + "/files/" + target
                            if component != "core" else target)
                    entry = (module_entries.get(path) if component != "core"
                             else core_entries.get(path))
                    if not entry or entry["sha256"] != item["sha256"]:
                        entry = core_entries.get(target)
                    if not entry or entry["sha256"] != item["sha256"]:
                        continue
                    _, data = reader.read(entry["path"], entry["mode"], item["sha256"], capture=True)
                    header = ("blob " + str(len(data))).encode("ascii") + b"\0"
                    if hashlib.sha1(header + data).hexdigest() != item["oid"]:
                        continue
                    proc.stdin.write(b"blob\ndata " + str(len(data)).encode("ascii") + b"\n")
                    proc.stdin.write(data)
                    proc.stdin.write(b"\n")
                    verified[(item["path"], item["oid"])] = item["sha256"]
            proc.stdin.write(b"done\n")
            proc.stdin.close()
            if proc.wait(timeout=30):
                raise ValueError("The private Git object store could not be initialized.")
            return verified
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            if not proc.stdin.closed:
                proc.stdin.close()

    def checkout(self, repo, commit, selection, component, *, initial=False):
        paths = {v["path"] for v in selection.values()} | {"manifests/releases/" + component + ".json"}
        if any(not self._safe_source(p) for p in paths):
            raise ValueError("Unsafe Git checkout path.")
        # Git may consult attributes in parent directories even when they are
        # outside the sparse worktree. Fetch those small control blobs as well.
        attributes = {".gitattributes"}
        for path in paths:
            parent = os.path.dirname(path)
            while parent:
                attributes.add(parent + "/.gitattributes")
                parent = os.path.dirname(parent)
        tree = self._tree(repo, commit, attributes)
        self._ensure_blobs(repo, set(tree.values()) | {v["oid"] for v in selection.values()})
        sparse = os.path.join(repo, ".git", "info", "sparse-checkout")
        desired = "".join("/" + p + "\n" for p in sorted(paths)).encode("ascii")
        with open(sparse, "rb") as stream:
            previous = stream.read()
        if previous != desired:
            _private_write(self.core, sparse, desired)
            if not initial:
                self._run(repo, "read-tree", "-mu", "HEAD")
        if initial:
            self._run(repo, "checkout", "--quiet", "--detach", commit)
        else:
            self._run(repo, "merge", "--quiet", "--ff-only", "--no-edit", commit)
        if self._run(repo, "rev-parse", "HEAD").decode().strip() != commit:
            raise ValueError("The Git checkout did not fast-forward.")
        self._check_repo(repo)
        if self._run(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignored"):
            raise ValueError("The private Git checkout has unexpected changes.")

    def open(self, component, release, modular, core, *, installed_version=None, registry=None,
             install=None):
        """Call under lock. A failed runtime transaction leaves only a private checkout ahead."""
        if component != "core":
            modular.module_id(component)
        name = "core" if component == "core" else "feature-" + component
        repo = os.path.join(self.root, name)
        target = release["commit"]
        fresh = not os.path.lexists(repo)
        temporary = None
        initial_baseline = None
        if fresh:
            temporary = tempfile.mkdtemp(prefix=".incoming-", dir=self.root)
            repo = temporary
        try:
            if fresh:
                self._init(repo)
            else:
                self._check_repo(repo)
                if self._run(repo, "status", "--porcelain=v1", "--untracked-files=all", "--ignored"):
                    raise ValueError("The private Git checkout has unexpected changes.")
            if fresh and component == "core" and installed_version:
                baseline = modular._api("commits/core-v" + installed_version, modular.fetch).get("sha")
                if not isinstance(baseline, str) or not modular.COMMIT.fullmatch(baseline):
                    raise ValueError("The installed core release cannot be resolved.")
                self._fetch(repo, baseline, initial=True)
                old_manifest = self.manifest(repo, baseline, component, modular, core)
                entries = {e["path"]: e["sha256"] for e in
                           registry["features"][core.CORE_FEATURE_ID]["owned_paths"]}
                if (old_manifest["version"] != installed_version or any(
                        entries.get(dst) != old_manifest["files"].get(src)
                        for src, dst in core.SOURCE_COMPONENTS.items())):
                    raise ValueError("The installed core differs from its published Git release.")
                self._run(repo, "update-ref", INSTALLED_REF, baseline)
                initial_baseline = baseline
            self._fetch(repo, target, initial=fresh and initial_baseline is None)
            manifest = self.manifest(repo, target, component, modular, core)
            if manifest != release["manifest"]:
                raise ValueError("The Git manifest differs from the resolved release.")
            if initial_baseline and self._run(repo, "merge-base", "--is-ancestor",
                                               initial_baseline, target, check=False) is None:
                raise ValueError("The release is not a fast-forward of the installed core.")
            if not fresh:
                baseline = self._run(repo, "rev-parse", "--verify", INSTALLED_REF, check=False)
                head = self._run(repo, "rev-parse", "HEAD").decode().strip()
                if baseline:
                    baseline = baseline.decode().strip()
                    if registry is not None and installed_version:
                        previous = self.manifest(repo, baseline, component, modular, core)
                        if not _matches_installed(previous, component, core, registry):
                            observed = self.manifest(repo, head, component, modular, core)
                            if not _matches_installed(observed, component, core, registry):
                                raise ValueError("The installed component and Git history disagree.")
                            self._run(repo, "update-ref", INSTALLED_REF, head, baseline)
                            baseline = head
                    if self._run(repo, "merge-base", "--is-ancestor", baseline, target, check=False) is None:
                        raise ValueError("The release is not a fast-forward of the installed component.")
                if baseline and head != baseline:
                    if self._run(repo, "merge-base", "--is-ancestor", baseline, head, check=False) is None:
                        raise ValueError("The private checkout has diverged.")
                    # A failed publication can leave Git ahead of the installed
                    # receipt. Keep the clean checkout and advance it; the old
                    # sparse blobs may never have been downloaded.
                    if self._run(repo, "merge-base", "--is-ancestor", head, target, check=False) is None:
                        raise ValueError("The pending Git checkout diverged from the release.")
                elif not baseline and head != target:
                    # A first feature installation may have failed before its
                    # receipt was written. Only advance its clean checkout.
                    if component == "core" or self._run(
                            repo, "merge-base", "--is-ancestor", head, target, check=False) is None:
                        raise ValueError("The private checkout has no installed identity.")
            selection = self.select(repo, target, component, manifest, core,
                install=install if fresh else None, registry=registry if fresh else None)
            self.checkout(repo, target, selection, component, initial=fresh)
            if temporary:
                destination = os.path.join(self.root, name)
                os.rename(temporary, destination)
                self.core._sync_directory(self.root)
                temporary = None
                repo = destination
            return repo, selection, manifest
        finally:
            if temporary:
                shutil.rmtree(temporary)

    def read(self, repo, selection, source, expected):
        item = selection.get(source)
        if not item or item["sha256"] != expected:
            raise ValueError("The Git component is outside the verified release.")
        path = os.path.join(repo, *item["path"].split("/"))
        self.core.reject_symlink_components(path)
        self.core.secure_file(path, None)
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            stamp = self.core._registry_file_stamp(info)
            if not 0 <= info.st_size <= MAX_BLOB:
                raise ValueError("The Git component exceeds its size limit.")
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(info.st_size)
                extra = stream.read(1)
            if (len(data) != info.st_size or extra or _sha(data) != expected or
                    self.core._registry_file_stamp(os.fstat(fd)) != stamp or
                    self.core._registry_file_stamp(os.lstat(path)) != stamp):
                raise ValueError("A checked-out Git component changed.")
            return path, data, stamp
        finally:
            os.close(fd)

    def committed(self, repo, commit):
        self._check_repo(repo)
        if self._run(repo, "rev-parse", "HEAD").decode().strip() != commit:
            raise ValueError("The Git checkout changed before recording installation.")
        self._run(repo, "update-ref", INSTALLED_REF, commit)


def _matches_installed(manifest, component, core, registry):
    features = registry["features"]
    if component == "core":
        record = features.get(core.CORE_FEATURE_ID, {})
        entries = {e["path"]: e["sha256"] for e in record.get("owned_paths", [])}
        return (record.get("version") == manifest["version"] and
                all(entries.get(dst) == manifest["files"].get(src)
                    for src, dst in core.SOURCE_COMPONENTS.items()))
    record = features.get("module-" + component, {})
    entries = {e["path"]: e["sha256"] for e in record.get("owned_paths", [])}
    prefix = "features/module-" + component + "/files/"
    return (record.get("version") == manifest["version"] and all(
        entries.get(prefix + path) == digest for path, digest in manifest["files"].items()))


def update_core(store, repo, selection, release, modular, core, install, ui):
    """Publish a verified Git release with the shared durable component journal."""
    manifest = release["manifest"]
    boot = "scripts/stock-first-bootstrap.py"
    boot_path, data, stamp = store.read(repo, selection, boot, manifest["files"][boot])
    if boot_path != os.path.join(repo, *boot.split("/")):
        raise ValueError("The core bootstrap must use its canonical Git path.")
    mapping, validation = modular._incoming_bootstrap(data, manifest, core, boot_path)
    incoming = types.ModuleType("stock_first_git_incoming_core")
    incoming.__file__ = boot_path
    exec(validation[1], incoming.__dict__)
    incoming._BOOTSTRAP_VALIDATION = (validation[0], validation[2])
    udisk = os.path.dirname(install)
    digests = {src: manifest["files"][src] for src in mapping}
    with core.operation_lock(udisk):
        pending = (core.CORE_UPDATE_JOURNAL, core.FEATURE_UPDATE_JOURNAL,
                   ".stock-first-feature-lifecycle.json", core.PROCD_STATE_JOURNAL,
                   ".stock-first-camera-nginx-transaction.json",
                   ".stock-first-camera-webcam-transaction.json", ".stock-first-recovery.json",
                   ".stock-first-config-restore-transaction.json")
        if any(os.path.lexists(os.path.join(udisk, p)) for p in pending):
            raise ValueError("Resume the pending transaction from independent recovery first.")
        registry_path = os.path.join(install, core.REGISTRY_NAME)
        core.reject_symlink_components(registry_path)
        core.secure_file(registry_path, 0o600)
        prior = core.load_json_unique(registry_path)
        core.validate_registry_data(prior, install, verify_files=False)
        if core.timelapse_pending(install, prior):
            raise ValueError("Resume the pending Timelapse recovery first.")
        components = _load_owned(core, install, prior, "scripts/stock-first-core-components.py")
        old_entries = components._entries(core, prior)
        replacement = json.loads(json.dumps(prior))
        record = replacement["features"][core.CORE_FEATURE_ID]
        record["version"] = incoming.APP_VERSION
        refs = components._references(incoming)
        entries = {p: dict(old_entries[p]) for p in refs}
        for src, dst in mapping.items():
            if dst in entries:
                raise ValueError("A Git component overlaps a protected reference.")
            entries[dst] = {"path": dst, "sha256": digests[src], "mode": 0o700,
                            "uid": 0, "gid": 0}
        record["owned_paths"] = [entries[p] for p in sorted(entries)]
        old, new, changed = components._plan(incoming, install, prior, replacement)
        controls = (CONTROL | set(incoming.RECOVERY_SUPPORT) | refs) & set(old)
        evidence = {}
        components.verify_core(incoming, install, prior, evidence=evidence,
                               capture_paths=set(changed), only_paths=controls | set(changed))

        # Bind only the changed files, recovery support and checker dependencies
        # to their checked-out identities. The remaining files stay in place.
        needed = {src for src, dst in mapping.items()
                  if dst in set(changed) | set(incoming.RECOVERY_SUPPORT) | CONTROL}
        staged, source_paths = {}, {}
        for src, dst in mapping.items():
            item = selection.get(src)
            if not item:
                raise ValueError("A core Git source is missing.")
            source_paths[dst] = os.path.join(repo, *item["path"].split("/"))
            if src in needed or dst in needed:
                path, content, identity = store.read(repo, selection, src, digests[src])
                staged[path] = (digests[src], identity, content)
        # The checker loads these adjacent helpers from its checkout.
        for src in ("scripts/integrity/stock-integrity-check.py",
                    "scripts/integrity/stock-baseline.py", "scripts/stock-first-reference.py"):
            if source_paths[mapping[src]] != os.path.join(repo, *src.split("/")):
                raise ValueError("The Git checker layout requires a guarded migration.")
        for path in refs:
            source_paths[path] = os.path.join(install, *path.split("/"))
        recovery = incoming._validate_recovery_package(repo, check_syntax=True,
            source_digests=digests, source_metadata_verified=True, staged_evidence=staged)
        identity = core._live_firmware_identity(install, "/", protected_only=True)
        preflight = core.automatic_preflight(udisk, install, verified_identity=identity,
            verified_package=(None, sum(len(proof[2]) for proof in staged.values())))
        _ref, library, key, device = core._reference_context(
            install, udisk, "/", preflight, verified_identity=identity)
        if device["build_fingerprint"] != core.load_approved_identity(install)["build_fingerprint"]:
            raise ValueError("The approved native build identity changed.")
        incoming._validate_recovery_package_against_retained(
            recovery, core._installed_recovery_store(install), library, key,
            device["build_fingerprint"])
        checker = source_paths[mapping["scripts/integrity/stock-integrity-check.py"]]
        session = core.ScopedStockCheckSession(repo, digests["scripts/integrity/stock-integrity-check.py"],
                                               staged)
        session.core_update = True
        reference = os.path.join(install, *core.APPROVED_DIR.split("/"))
        def stock_check(event):
            # The checker imports adjacent helpers. Recheck their identities at
            # each use, including after publication.
            for path, (digest, _stamp, _data) in staged.items():
                core._verified_staged_bytes(path, digest, staged)
            return core.run_checker_file(checker, reference, print_output=False,
                event=event, operation_scoped=True, session=session) == 0
        if not stock_check("git_core_pre_update_integrity"):
            raise ValueError("Live native integrity failed; the update is blocked.")
        verified_files = {dst: digests[src] for src, dst in mapping.items()}
        verified_files.update({p: old[p]["sha256"] for p in refs})
        incoming._publish_retained_recovery(install, library, key, device["build_fingerprint"],
            core._import_baseline(install)._rename_noreplace, verified_files=verified_files,
            source_paths=source_paths, staged_evidence=staged)
        services = core._affected_core_services(prior, digests)
        def post(_registry, mount):
            return core._update_mount_identity(install) == mount and stock_check("git_core_post_update_integrity")
        def commit():
            return core._append_library_history(install, udisk, "core_update",
                {"result": "verified", "version": incoming.APP_VERSION})
        components.publish(incoming, udisk, install, repo, prior, replacement, old, new, changed,
            services, post, commit=commit, recovery_key=key,
            build_fingerprint=device["build_fingerprint"], core_evidence=evidence,
            staged_evidence=staged, source_paths=source_paths,
            verification_paths=controls | set(changed),
            compiled_bootstrap_sha256=recovery["compiled_bootstrap_sha256"])
    try:
        store.committed(repo, release["commit"])
    except (OSError, ValueError):
        ui.status("WARN", "Core installed; the private Git receipt will be reconciled on the next update.")
    return True


def update_feature(store, repo, selection, release, modular, core, manager, component):
    inverse = {dst: src for src, dst in core.SOURCE_COMPONENTS.items()}
    def read_source(target, expected):
        if target not in inverse:
            raise ValueError("The feature requires a newer core layout.")
        return store.read(repo, selection, inverse[target], expected)[1]
    result = modular.install_module(manager, core, component, release, read_source=read_source)
    if result:
        try:
            store.committed(repo, release["commit"])
        except (OSError, ValueError):
            manager.ui.status("WARN", "Feature installed; the Git receipt needs reconciliation.")
    return result

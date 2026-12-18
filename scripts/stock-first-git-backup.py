#!/usr/bin/env python3
"""Private, local-only Git history bundles of verified configuration snapshots."""

import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
import time
import zipfile

DIRECTORY = "stock-first-git-backups"
GITHUB_DIRECTORY = "stock-first-github-local-history"
REF = "refs/heads/config-history"
MAX_BUNDLE = 128 * 1024 * 1024
MAX_SNAPSHOTS = 100
HEX = re.compile(r"^[0-9a-f]{40}$")
SHA = re.compile(r"^[0-9a-f]{64}$")


def _private_directory(path):
    info = os.lstat(path)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0
            or stat.S_IMODE(info.st_mode) != 0o700):
        raise RuntimeError("The Git backup directory is not private.")
    return info


def _private_read(path, limit, digest=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_size > limit):
            raise RuntimeError("A Git backup file has unsafe metadata.")
        h = hashlib.sha256()
        chunks = []
        size = 0
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                raise RuntimeError("The Git backup exceeds its size limit.")
            h.update(chunk)
            if not digest:
                chunks.append(chunk)
        after = os.fstat(fd)
        if (info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns) != (
                after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise RuntimeError("The Git backup changed during verification.")
        return h.hexdigest() if digest else b"".join(chunks)
    finally:
        os.close(fd)


def git_executable():
    for candidate in ("/usr/bin/git", "/bin/git", "/opt/bin/git"):
        if not os.path.isfile(candidate) or not os.access(candidate, os.X_OK):
            continue
        path = os.path.realpath(candidate)
        parts = path.split(os.sep)
        current = os.sep
        for part in filter(None, parts):
            current = os.path.join(current, part)
            info = os.lstat(current)
            if info.st_uid != 0 or info.st_mode & 0o022 or stat.S_ISLNK(info.st_mode):
                raise RuntimeError("The installed Git executable is not trusted.")
        if not stat.S_ISREG(os.stat(path).st_mode):
            raise RuntimeError("The installed Git executable is invalid.")
        return path
    raise RuntimeError("Git is not installed. No dependency was installed automatically.")


def _quote_path(path):
    # Git's C-quoted path format accepts octal bytes, including UTF-8 names.
    return b'"' + b"".join(("\\%03o" % byte).encode("ascii")
                           for byte in path.encode("utf-8")) + b'"'


def _import_stream(archive, stream, parent):
    with zipfile.ZipFile(archive) as source:
        manifest = source.read("manifest.json")
        entries = json.loads(manifest)["entries"]
        names = ["manifest.json"]
        for name, entry in sorted(entries.items()):
            if (not name or any(part in ("", ".", "..") or part.casefold() == ".git"
                                for part in name.split("/")) or "\\" in name
                    or any(ord(c) < 32 or ord(c) == 127 for c in name)):
                raise RuntimeError("A configuration path cannot be stored safely in Git.")
            if entry["kind"] == "file":
                names.append("config/" + name)
        expected = set(names)
        if len(source.namelist()) != len(expected) or set(source.namelist()) != expected:
            raise RuntimeError("The snapshot entries do not match its manifest.")
        marks = []
        for mark, name in enumerate(names, 1):
            data = source.read(name)
            stream.write(("blob\nmark :{}\ndata {}\n".format(mark, len(data))).encode())
            stream.write(data + b"\n")
            marks.append((mark, name))
        message = b"Configuration snapshot\n"
        stream.write(("commit " + REF + "\ncommitter Stock First <local@localhost> "
                      + str(int(time.time())) + " +0000\ndata " + str(len(message)) + "\n").encode())
        stream.write(message)
        if parent:
            stream.write(("from " + parent + "\n").encode())
        stream.write(b"deleteall\n")
        for mark, name in marks:
            stream.write(("M 100644 :{} ".format(mark)).encode() + _quote_path(name) + b"\n")
        stream.write(b"\ndone\n")


def github_history(udisk_root):
    """List verified metadata from the separate sanitized history, without network access."""
    root = os.path.join(udisk_root, GITHUB_DIRECTORY)
    if not os.path.lexists(root):
        return []
    _private_directory(root)
    names = sorted(os.listdir(root))
    if (len(names) > MAX_SNAPSHOTS or
            names != ["{:08d}".format(i) for i in range(1, len(names) + 1)]):
        raise RuntimeError("The private Git history has unexpected entries.")
    result = []
    for name in names:
        folder = os.path.join(root, name)
        _private_directory(folder)
        if set(os.listdir(folder)) != {"history.bundle", "manifest.json"}:
            raise RuntimeError("A private Git history entry is incomplete.")
        meta = json.loads(_private_read(os.path.join(folder, "manifest.json"), 4096))
        if (not isinstance(meta, dict) or set(meta) != {"schema", "sequence", "commit", "bundle_sha256"}
                or meta["schema"] != 1 or meta["sequence"] != int(name)
                or not isinstance(meta["commit"], str) or not HEX.fullmatch(meta["commit"])
                or not isinstance(meta["bundle_sha256"], str) or not SHA.fullmatch(meta["bundle_sha256"])):
            raise RuntimeError("A private Git history entry is invalid.")
        result.append(meta)
    return result


def read_github_history(udisk_root, sequence, sandbox, path_validator=None):
    """Read a verified sanitized snapshot using the private, network-disabled Git runtime."""
    history = github_history(udisk_root)
    if type(sequence) is not int or not 1 <= sequence <= len(history):
        raise ValueError("Select an existing private history entry.")
    meta = history[sequence - 1]
    path = os.path.join(udisk_root, GITHUB_DIRECTORY, "{:08d}".format(sequence), "history.bundle")
    data = _private_read(path, MAX_BUNDLE)
    if hashlib.sha256(data).hexdigest() != meta["bundle_sha256"]:
        raise RuntimeError("The private Git bundle failed verification.")
    with tempfile.TemporaryDirectory(prefix="stock-first-git-read-") as stage:
        enter = sandbox(stage)
        bundle = os.path.join(stage, "history.bundle")
        with open(bundle, "xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data)
        env = {"PATH": "/opt/bin", "HOME": "/", "TMPDIR": "/tmp", "LC_ALL": "C",
               "GIT_EXEC_PATH": "/opt/bin", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": "/opt/etc/stock-first-empty.gitconfig",
               "GIT_CONFIG_SYSTEM": "/opt/etc/stock-first-empty.gitconfig",
               "GIT_TERMINAL_PROMPT": "0", "GIT_ALLOW_PROTOCOL": "file",
               "GIT_NO_REPLACE_OBJECTS": "1"}
        deadline = time.monotonic() + 15
        def git(args):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise RuntimeError("Private Git history read timed out.")
            try:
                result = subprocess.run(["/opt/bin/git", "-c", "gc.auto=0"] + args,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    env=env, preexec_fn=enter, timeout=remaining, check=False)
            except subprocess.TimeoutExpired:
                raise RuntimeError("Private Git history read timed out.") from None
            if result.returncode or len(result.stdout) > 2 * 1024 * 1024:
                raise RuntimeError("Private Git history could not be read.")
            return result.stdout
        if git(["--version"]).strip() != b"git version 2.50.1":
            raise RuntimeError("The private Git runtime version could not be verified.")
        git(["init", "--bare", "--template=", "/repo"])
        base = ["--git-dir", "/repo"]
        if git(base + ["bundle", "list-heads", "/history.bundle"]).decode().splitlines() != [
                meta["commit"] + " " + REF]:
            raise RuntimeError("The private Git bundle head differs.")
        git(base + ["bundle", "verify", "/history.bundle"])
        git(base + ["bundle", "unbundle", "/history.bundle"])
        commit = meta["commit"]
        manifest = json.loads(git(base + ["show", commit + ":manifest.json"]))
        entries = manifest.get("entries") if isinstance(manifest, dict) else None
        if not isinstance(entries, dict) or len(entries) > (128 if path_validator else 3):
            raise RuntimeError("The private Git snapshot is invalid.")
        files = {}
        for name, entry in entries.items():
            valid = (path_validator(name) if path_validator else
                     name in ("printer.cfg", "printer_params.cfg", "input_shaper.cfg"))
            if not valid or not isinstance(entry, dict):
                raise RuntimeError("The private Git snapshot contains an unsupported file.")
            content = git(base + ["show", commit + ":config/" + name])
            if hashlib.sha256(content).hexdigest() != entry.get("sha256"):
                raise RuntimeError("The private Git snapshot content differs.")
            files[name] = content.decode("utf-8")
        return files


def create_git_backup(udisk_root, source_directory, backup, rename_noreplace,
                      seconds=15, progress=None, sandbox=None, snapshot_callback=None,
                      skip_unchanged=False, snapshot_transform=None, directory=DIRECTORY,
                      prepared_snapshot=None):
    """Publish a new private full bundle. Never contact a remote or modify source."""
    if directory not in (DIRECTORY, GITHUB_DIRECTORY):
        raise ValueError("Invalid private Git history directory.")
    if directory == GITHUB_DIRECTORY and snapshot_transform is None:
        raise ValueError("GitHub history requires sanitized snapshots.")
    executable = "/opt/bin/git" if sandbox else git_executable()
    deadline = time.monotonic() + seconds

    def remaining():
        value = deadline - time.monotonic()
        if value <= 0:
            raise RuntimeError("Git backup exceeded its operation time limit.")
        return value

    root_fd = backup._open_directory(udisk_root)
    try:
        try:
            os.mkdir(directory, 0o700, dir_fd=root_fd)
            os.fsync(root_fd)
        except FileExistsError:
            pass
    finally:
        os.close(root_fd)
    root = os.path.join(udisk_root, directory)
    root_info = _private_directory(root)
    names = sorted(os.listdir(root))
    if (len(names) >= MAX_SNAPSHOTS or
            any(not re.fullmatch(r"[0-9]{8}", n) for n in names) or
            names != ["{:08d}".format(i) for i in range(1, len(names) + 1)]):
        raise RuntimeError("The Git backup directory contains unexpected or incomplete entries.")
    parent = None
    previous = None
    if names:
        last = os.path.join(root, names[-1])
        _private_directory(last)
        if set(os.listdir(last)) != {"history.bundle", "manifest.json"}:
            raise RuntimeError("The previous Git backup is incomplete.")
        meta = json.loads(_private_read(os.path.join(last, "manifest.json"), 4096))
        if (set(meta) != {"schema", "sequence", "commit", "bundle_sha256"}
                or meta["schema"] != 1 or meta["sequence"] != len(names)
                or not isinstance(meta["commit"], str) or not HEX.fullmatch(meta["commit"])
                or not isinstance(meta["bundle_sha256"], str)
                or not SHA.fullmatch(meta["bundle_sha256"])):
            raise RuntimeError("The previous Git backup metadata is invalid.")
        previous = os.path.join(last, "history.bundle")
        if _private_read(previous, MAX_BUNDLE, digest=True) != meta["bundle_sha256"]:
            raise RuntimeError("The previous Git bundle failed verification.")
        parent = meta["commit"]

    with tempfile.TemporaryDirectory(prefix=".stage-", dir=root) as stage:
        enter = sandbox(stage) if sandbox else None
        repo = os.path.join(stage, "repo")
        if sandbox and previous:
            copied = os.path.join(stage, "previous.bundle")
            with open(copied, "xb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(_private_read(previous, MAX_BUNDLE))
            if _private_read(copied, MAX_BUNDLE, digest=True) != meta["bundle_sha256"]:
                raise RuntimeError("The private Git input changed.")
            previous = copied
        env = {"PATH": "/usr/bin:/bin", "HOME": stage, "LC_ALL": "C",
               "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
               "GIT_CONFIG_SYSTEM": "/dev/null", "GIT_TERMINAL_PROMPT": "0",
               "GIT_ALLOW_PROTOCOL": "file", "GIT_NO_REPLACE_OBJECTS": "1"}
        if sandbox:
            env.update({"PATH": "/opt/bin", "HOME": "/", "TMPDIR": "/tmp",
                        "GIT_EXEC_PATH": "/opt/bin",
                        "GIT_CONFIG_GLOBAL": "/opt/etc/stock-first-empty.gitconfig",
                        "GIT_CONFIG_SYSTEM": "/opt/etc/stock-first-empty.gitconfig"})

        def git(args, stdin=subprocess.DEVNULL):
            if sandbox:
                args = [("/" + os.path.relpath(arg, stage).replace(os.sep, "/"))
                        if isinstance(arg, str) and arg.startswith(stage + os.sep) else arg
                        for arg in args]
            try:
                result = subprocess.run([executable, "-c", "gc.auto=0"] + args, stdin=stdin,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                        env=env, timeout=remaining(), check=False,
                                        **({"preexec_fn": enter} if enter else {}))
            except subprocess.TimeoutExpired:
                raise RuntimeError("Git backup exceeded its operation time limit.") from None
            if result.returncode:
                raise RuntimeError("The local Git backup operation failed.")
            return result.stdout.strip()

        if sandbox and git(["--version"]) != b"git version 2.50.1":
            raise RuntimeError("The private Git runtime version could not be verified.")
        git(["init", "--bare", "--template=", repo])
        base = ["--git-dir", repo]
        if previous:
            heads = git(base + ["bundle", "list-heads", previous]).decode("ascii").splitlines()
            if heads != [parent + " " + REF]:
                raise RuntimeError("The previous Git bundle has an unexpected head.")
            git(base + ["bundle", "verify", previous])
            git(base + ["bundle", "unbundle", previous])
            git(base + ["update-ref", REF, parent])

        def snapshot_progress(*values):
            remaining()
            if progress:
                progress(*values)

        snapshot = (prepared_snapshot(stage) if prepared_snapshot else
                    backup.create_backup(stage, source_directory, rename_noreplace,
                                         progress=snapshot_progress))
        if snapshot_callback:
            snapshot_callback(snapshot)
        if snapshot_transform:
            snapshot = snapshot_transform(snapshot, stage)
        if skip_unchanged and parent:
            def content_identity(manifest):
                return {name: {k: v for k, v in entry.items() if k != "mtime_ns"}
                        for name, entry in manifest["entries"].items()}
            with zipfile.ZipFile(snapshot) as archive:
                current = json.loads(archive.read("manifest.json"))
            previous_manifest = json.loads(git(base + ["show", parent + ":manifest.json"]))
            if content_identity(current) == content_identity(previous_manifest):
                return None
        stream_path = os.path.join(stage, "import")
        with open(stream_path, "xb") as stream:
            os.chmod(stream_path, 0o600)
            _import_stream(snapshot, stream, parent)
        with open(stream_path, "rb") as stream:
            git(base + ["fast-import", "--quiet", "--done"], stdin=stream)
        commit = git(base + ["rev-parse", REF]).decode("ascii")
        if not HEX.fullmatch(commit):
            raise RuntimeError("The new Git commit is invalid.")

        published = os.path.join(stage, "published")
        os.mkdir(published, 0o700)
        bundle = os.path.join(published, "history.bundle")
        git(base + ["bundle", "create", bundle, REF])
        os.chmod(bundle, 0o600)
        git(base + ["bundle", "verify", bundle])
        if git(base + ["bundle", "list-heads", bundle]).decode("ascii").splitlines() != [
                commit + " " + REF]:
            raise RuntimeError("The new Git bundle has an unexpected head.")
        digest = _private_read(bundle, MAX_BUNDLE, digest=True)
        meta = {"schema": 1, "sequence": len(names) + 1, "commit": commit,
                "bundle_sha256": digest}
        with open(os.path.join(published, "manifest.json"), "xb") as stream:
            os.chmod(stream.name, 0o600)
            stream.write(backup._canonical(meta))
            stream.flush()
            os.fsync(stream.fileno())
        with open(bundle, "rb") as stream:
            os.fsync(stream.fileno())
        fd = os.open(published, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        current = _private_directory(root)
        if (current.st_dev, current.st_ino) != (root_info.st_dev, root_info.st_ino):
            raise RuntimeError("The Git backup destination changed.")
        remaining()
        final = os.path.join(root, "{:08d}".format(len(names) + 1))
        rename_noreplace(published, final)
        for directory in (root, stage):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
        return final

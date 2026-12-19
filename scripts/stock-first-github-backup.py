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
V2_PATHS = {"readable": "stock-first-config-backups/v2/readable",
            "encrypted": "stock-first-config-backups/v2/encrypted"}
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
            limit = (48 * 1024 * 1024 if method == "GET" and suffix.startswith("/git/blobs/")
                     else MAX_BYTES)
            with self._opener.open(request, timeout=30 if limit > MAX_BYTES else 8) as response:
                raw = response.read(limit + 1)
            if len(raw) > limit:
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

    def _blob(self, sha):
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise RemoteError("Invalid Git object identity.")
        item = self.request("GET", "/git/blobs/" + sha)
        if not isinstance(item, dict) or item.get("encoding") != "base64":
            raise RemoteError("Invalid Git blob.")
        try:
            data = base64.b64decode(item["content"], validate=False)
        except (ValueError, KeyError, TypeError):
            raise RemoteError("Invalid Git blob.") from None
        if hashlib.sha1(("blob {}\0".format(len(data))).encode() + data).hexdigest() != sha:
            raise RemoteError("Git blob identity differs.")
        return data

    def _tree(self, commit):
        if not isinstance(commit, str) or not SHA.fullmatch(commit):
            raise RemoteError("Invalid Git commit.")
        item = self.request("GET", "/git/commits/" + commit)
        sha = item.get("tree", {}).get("sha") if isinstance(item, dict) else None
        if not isinstance(sha, str) or not SHA.fullmatch(sha):
            raise RemoteError("Invalid Git tree.")
        tree = self.request("GET", "/git/trees/" + sha + "?recursive=1")
        if not isinstance(tree, dict) or tree.get("truncated") or not isinstance(tree.get("tree"), list):
            raise RemoteError("The complete repository tree could not be verified.")
        return sha, {entry["path"]: entry for entry in tree["tree"]
                     if isinstance(entry, dict) and isinstance(entry.get("path"), str)}

    def _v2_manifest(self, mode, tree, formats):
        prefix = V2_PATHS[mode]
        entry = tree.get(prefix + "/manifest.json")
        if entry is None:
            return None
        if entry.get("type") != "blob" or entry.get("mode") != "100644":
            raise RemoteError("The backup manifest path is not a regular file.")
        try:
            raw = self._blob(entry["sha"])
            if len(raw) > MAX_BYTES:
                raise ValueError()
            manifest = json.loads(raw)
            if mode == "readable":
                formats.validate_manifest(manifest)
            elif (not isinstance(manifest, dict) or set(manifest) != {"format", "files"} or
                  manifest["format"] != formats.ENCRYPTED or
                  not isinstance(manifest["files"], dict) or set(manifest["files"]) != {"archive.age"}):
                raise ValueError()
            else:
                item = manifest["files"]["archive.age"]
                if (not isinstance(item, dict) or set(item) != {"size", "sha256", "git_sha"} or
                        type(item["size"]) is not int or not 0 < item["size"] <= formats.MAX_TOTAL + 3145728 or
                        not re.fullmatch(r"[0-9a-f]{64}", str(item["sha256"])) or
                        not SHA.fullmatch(str(item["git_sha"]))):
                    raise ValueError()
            for name, info in manifest["files"].items():
                remote = tree.get(prefix + "/files/" + name)
                if (not remote or remote.get("type") != "blob" or remote.get("mode") != "100644"
                        or remote.get("sha") != info["git_sha"]):
                    raise ValueError()
            return manifest
        except (ValueError, KeyError, TypeError):
            raise RemoteError("The existing backup was changed or has an invalid manifest.") from None

    def sync_files(self, mode, files, formats):
        """Publish only our verified paths on the current head; never force an update."""
        if mode not in V2_PATHS:
            raise ValueError("Invalid backup mode.")
        prefix = V2_PATHS[mode]
        if mode == "readable":
            manifest = formats.readable_manifest(files)
        else:
            if set(files) != {"archive.age"} or not files["archive.age"].startswith(b"age-encryption.org/v1\n"):
                raise ValueError("Invalid encrypted backup.")
            data = files["archive.age"]
            manifest = {"format": formats.ENCRYPTED, "files": {"archive.age": {
                "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                "git_sha": formats.git_blob(data)}}}
        branch = self.verify_private()
        ref = "/git/ref/heads/" + urllib.parse.quote(branch, safe="/")
        head = self.request("GET", ref).get("object", {}).get("sha")
        tree_sha, tree = self._tree(head)
        old = self._v2_manifest(mode, tree, formats)
        if old == manifest:
            return "unchanged"
        previous = old["files"] if old else {}
        targets = {prefix + "/files/" + name: data for name, data in files.items()}
        for path in targets:
            if path in tree and path[len(prefix + "/files/"):] not in previous:
                raise RemoteError("A backup path contains unrelated repository content.")
            parts = path.split("/")
            if any(tree.get("/".join(parts[:i]), {}).get("type") == "blob"
                   for i in range(1, len(parts))):
                raise RemoteError("A backup path conflicts with repository content.")
        targets[prefix + "/manifest.json"] = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
        updates = []
        for path, data in sorted(targets.items()):
            sha = formats.git_blob(data)
            if tree.get(path, {}).get("sha") == sha:
                continue
            result = self._write("POST", "/git/blobs", {
                "content": base64.b64encode(data).decode(), "encoding": "base64"})
            if result.get("sha") != sha:
                raise RemoteError("GitHub returned an unexpected blob identity.")
            updates.append({"path": path, "mode": "100644", "type": "blob", "sha": sha})
        for name in sorted(set(previous) - set(files)):
            updates.append({"path": prefix + "/files/" + name, "mode": "100644",
                            "type": "blob", "sha": None})
        new_tree = self._write("POST", "/git/trees", {"base_tree": tree_sha, "tree": updates}).get("sha")
        if not isinstance(new_tree, str) or not SHA.fullmatch(new_tree):
            raise RemoteError("GitHub returned an invalid tree.")
        message = "Stock First {} backup {}".format(mode, time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))
        commit = self._write("POST", "/git/commits", {"message": message,
                             "tree": new_tree, "parents": [head]}).get("sha")
        if not isinstance(commit, str) or not SHA.fullmatch(commit):
            raise RemoteError("GitHub returned an invalid commit.")
        self._write("PATCH", "/git/refs/heads/" + urllib.parse.quote(branch, safe="/"),
                    {"sha": commit, "force": False})
        return "uploaded"

    def history_v2(self, mode):
        if mode not in V2_PATHS:
            raise ValueError("Invalid backup mode.")
        self.verify_private()
        path = urllib.parse.quote(V2_PATHS[mode] + "/manifest.json", safe="")
        return self.request("GET", "/commits?path=" + path + "&per_page=30")

    def read_v2(self, mode, commit, formats):
        if mode not in V2_PATHS:
            raise ValueError("Invalid backup mode.")
        self.verify_private()
        _sha, tree = self._tree(commit)
        manifest = self._v2_manifest(mode, tree, formats)
        if not manifest:
            raise RemoteError("No supported backup exists at the selected commit.")
        files = {}
        for name, info in manifest["files"].items():
            data = self._blob(info["git_sha"])
            if len(data) != info["size"] or hashlib.sha256(data).hexdigest() != info["sha256"]:
                raise RemoteError("The backup content failed verification.")
            files[name] = data
        if mode == "readable" and formats.readable_manifest(files) != manifest:
            raise RemoteError("The readable backup failed verification.")
        return files


def settings(value):
    base = {"url", "interval_minutes", "on_change"}
    extended = base | {"mode", "paths", "recovery_paths", "recipient"}
    if (not isinstance(value, dict) or set(value) not in (base, extended) or
            type(value["interval_minutes"]) is not int or
            not 15 <= value["interval_minutes"] <= 10080 or
            type(value["on_change"]) is not bool):
        raise ValueError("Invalid backup settings.")
    repository(value["url"])
    if set(value) == extended:
        if (value["mode"] not in ("readable", "encrypted", "both") or
                not isinstance(value["paths"], list) or len(value["paths"]) > 128 or
                any(not isinstance(p, str) or len(p) > 240 for p in value["paths"]) or
                len(set(value["paths"])) != len(value["paths"]) or
                not isinstance(value["recovery_paths"], list) or len(value["recovery_paths"]) > 1024 or
                any(not isinstance(p, str) or len(p) > 240 for p in value["recovery_paths"]) or
                len(set(value["recovery_paths"])) != len(value["recovery_paths"]) or
                not isinstance(value["recipient"], str)):
            raise ValueError("Invalid backup preferences.")
    return value


def preferences(config, formats):
    settings(config)
    if "mode" not in config:
        raise ValueError("Choose backup and encryption settings before backing up.")
    if (any(not formats.safe_path(path) for path in config["paths"]) or
            any(not formats.safe_recovery_path(path) for path in config["recovery_paths"])):
        raise ValueError("A selected configuration path is unsupported.")
    if config["mode"] in ("readable", "both") and not config["paths"]:
        raise ValueError("Select files for readable backup first.")
    if config["mode"] in ("encrypted", "both"):
        formats.recipient(config["recipient"])
        if not config["recovery_paths"]:
            raise ValueError("Select files for encrypted recovery first.")
    return config


def _save_encrypted(udisk, ciphertext, content_sha, rename_noreplace):
    """Keep immutable, private encrypted recovery versions, including offline copies."""
    directory = "stock-first-github-encrypted"
    root = os.path.join(udisk, directory)
    fd = os.open(udisk, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            os.mkdir(directory, 0o700, dir_fd=fd)
            os.fsync(fd)
        except FileExistsError:
            pass
        folder = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
        try:
            info = os.fstat(folder)
            if (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (0, 0, 0o700):
                raise ValueError("The encrypted backup directory is not private.")
        finally:
            os.close(folder)
    finally:
        os.close(fd)
    names = sorted(os.listdir(root))
    if len(names) >= 100 or names != ["{:08d}".format(i) for i in range(1, len(names) + 1)]:
        raise ValueError("The encrypted backup history needs review.")
    if names:
        last = os.path.join(root, names[-1])
        info = os.lstat(last)
        if (not stat.S_ISDIR(info.st_mode) or
                (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (0, 0, 0o700) or
                set(os.listdir(last)) != {"archive.age", "manifest.json"}):
            raise ValueError("The encrypted backup history is invalid.")
        def private_read(name, limit):
            handle = os.open(os.path.join(last, name), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            try:
                st = os.fstat(handle)
                if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > limit or
                        (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) != (0, 0, 0o600)):
                    raise ValueError("Encrypted backup metadata is unsafe.")
                with os.fdopen(os.dup(handle), "rb") as stream:
                    return stream.read(limit + 1)
            finally:
                os.close(handle)
        meta = json.loads(private_read("manifest.json", 4096))
        existing = private_read("archive.age", 36 * 1024 * 1024)
        if (not isinstance(meta, dict) or set(meta) != {"schema", "content_sha256", "cipher_sha256", "recipient_sha256"}
                or meta["schema"] != 1 or hashlib.sha256(existing).hexdigest() != meta["cipher_sha256"]
                or not existing.startswith(b"age-encryption.org/v1\n")):
            raise ValueError("The encrypted backup failed verification.")
        if meta["content_sha256"] == content_sha[0] and meta["recipient_sha256"] == content_sha[1]:
            return existing, False
    if ciphertext is None:
        return None, False
    if not ciphertext.startswith(b"age-encryption.org/v1\n"):
        raise ValueError("Invalid encrypted backup.")
    with tempfile.TemporaryDirectory(prefix=".stage-", dir=root) as stage:
        meta = {"schema": 1, "content_sha256": content_sha[0], "recipient_sha256": content_sha[1],
                "cipher_sha256": hashlib.sha256(ciphertext).hexdigest()}
        for name, data in (("archive.age", ciphertext), ("manifest.json", json.dumps(meta, sort_keys=True).encode())):
            with open(os.path.join(stage, name), "xb") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        handle = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)
        rename_noreplace(stage, os.path.join(root, "{:08d}".format(len(names) + 1)))
        handle = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(handle)
        finally:
            os.close(handle)
    return ciphertext, True


def encrypted_history(udisk, sequence=None):
    root = os.path.join(udisk, "stock-first-github-encrypted")
    if not os.path.lexists(root):
        return [] if sequence is None else None
    info = os.lstat(root)
    if not stat.S_ISDIR(info.st_mode) or (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (0, 0, 0o700):
        raise ValueError("The encrypted backup directory is not private.")
    names = sorted(os.listdir(root))
    if len(names) > 100 or names != ["{:08d}".format(i) for i in range(1, len(names) + 1)]:
        raise ValueError("The encrypted backup history needs review.")
    if sequence is None:
        return names
    if type(sequence) is not int or not 1 <= sequence <= len(names):
        raise ValueError("Choose a listed encrypted backup.")
    folder = os.path.join(root, names[sequence - 1])
    info = os.lstat(folder)
    if (not stat.S_ISDIR(info.st_mode) or (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (0, 0, 0o700)
            or set(os.listdir(folder)) != {"archive.age", "manifest.json"}):
        raise ValueError("The encrypted backup entry is unsafe.")
    def read(name, limit):
        fd = os.open(os.path.join(folder, name), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            st = os.fstat(fd)
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_size > limit or
                    (st.st_uid, st.st_gid, stat.S_IMODE(st.st_mode)) != (0, 0, 0o600)):
                raise ValueError("The encrypted backup file is unsafe.")
            with os.fdopen(os.dup(fd), "rb") as stream:
                data = stream.read(limit + 1)
            if len(data) != st.st_size:
                raise ValueError("The encrypted backup changed.")
            return data
        finally:
            os.close(fd)
    manifest = json.loads(read("manifest.json", 4096))
    data = read("archive.age", 36 * 1024 * 1024)
    if (not isinstance(manifest, dict) or manifest.get("schema") != 1 or
            hashlib.sha256(data).hexdigest() != manifest.get("cipher_sha256") or
            not data.startswith(b"age-encryption.org/v1\n")):
        raise ValueError("The encrypted backup failed verification.")
    return data


def run_backup_v2(root, core, recovery, backup, git, entware, baseline, formats, *, remote=True):
    """Create local versions first; remote failures leave those versions intact."""
    udisk = os.path.dirname(root)
    source = os.path.join(udisk, "printer_data", "config")
    with core.operation_lock(udisk):
        core.secure_file(os.path.join(root, core.REGISTRY_NAME))
        registry = core.load_json_unique(os.path.join(root, core.REGISTRY_NAME))
        core.validate_registry_data(registry, root, verify_files=False)
        manager = recovery.RecoveryManager(root, None, bootstrap_module=core)
        manager._require_no_owned_exchange()
        safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
        if not safe:
            raise ValueError(reason)
        manager._verify_feature_scope("github-backup")
        manager._verify_feature_scope("entware")
        config, client = connection(root, core, registry)
        preferences(config, formats)
        encrypted = config["mode"] in ("encrypted", "both")
        age = entware.age_executable(root, registry) if encrypted else None
        results, uploads = {}, {}
        with tempfile.TemporaryDirectory(prefix=".stock-first-backup-", dir=udisk) as stage:
            raw = backup.create_backup(stage, source, baseline._rename_noreplace)
            files, excluded = (formats.scan_archive(raw, backup) if config["mode"] in ("readable", "both")
                               else ({}, {}))
            if config["mode"] in ("readable", "both"):
                selected = formats.select_files(files, config["paths"])
                archive = formats.recovery_archive(selected, backup)
                def prepared(folder):
                    path = os.path.join(folder, "reviewed.zip")
                    with open(path, "xb") as stream:
                        os.fchmod(stream.fileno(), 0o600)
                        stream.write(archive)
                    return path
                local = git.create_git_backup(udisk, source, backup, baseline._rename_noreplace,
                    sandbox=lambda folder: entware.git_sandbox(root, registry, folder),
                    skip_unchanged=True, directory=git.GITHUB_DIRECTORY,
                    snapshot_transform=lambda path, folder: path, prepared_snapshot=prepared)
                results["readable"] = "created" if local else "unchanged"
                uploads["readable"] = selected
            if encrypted:
                recovery_files, recovery_excluded = formats.scan_archive(raw, backup, encrypted=True)
                excluded.update(recovery_excluded)
                selected = formats.select_files(recovery_files, config["recovery_paths"], limit=1024, encrypted=True)
                archive = formats.recovery_archive(selected, backup, encrypted=True)
                identity = (hashlib.sha256(archive).hexdigest(),
                            hashlib.sha256(config["recipient"].encode()).hexdigest())
                # Check the last local version before encrypting again.
                ciphertext, changed = _save_encrypted(udisk, None, identity, baseline._rename_noreplace)
                if ciphertext is None:
                    ciphertext = formats.encrypt(archive, config["recipient"], age)
                    ciphertext, changed = _save_encrypted(udisk, ciphertext, identity, baseline._rename_noreplace)
                results["encrypted"] = "created" if changed else "unchanged"
                uploads["encrypted"] = {"archive.age": ciphertext}
        results["excluded_count"] = len(excluded)
        for mode, files in uploads.items():
            if not remote:
                results[mode + "_remote"] = "not requested"
                continue
            try:
                results[mode + "_remote"] = client.sync_files(mode, files, formats)
            except RemoteError:
                results[mode + "_remote"] = "unavailable; local history retained"
        return results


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
                info.st_size > 262144):
            raise ValueError("Backup settings have unsafe metadata.")
        data = os.read(fd, 262145)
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
    return import_review_files({name: text.encode() for name, text in payload["files"].items()},
                               udisk, backup, rename_noreplace)


def import_review_files(files, udisk, backup, rename_noreplace):
    """Publish verified backup bytes for Option 20; never write native files."""
    if (not isinstance(files, dict) or not 1 <= len(files) <= backup.MAX_ENTRIES or
            any(not isinstance(p, str) or not all(backup._safe_name(x) and x.casefold() != ".git"
                for x in p.split("/")) or not isinstance(d, bytes) or len(d) > backup.MAX_FILE_BYTES
                for p, d in files.items()) or sum(map(len, files.values())) > backup.MAX_TOTAL_BYTES):
        raise ValueError("Invalid backup review files.")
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
                for name, data in sorted(files.items()):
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
    next_probe = 0
    current = None
    while True:
        try:
            config = settings(read_settings())
            now = clock()
            if config["on_change"] and fingerprint and now >= next_probe:
                current = fingerprint()
                next_probe = now + min(900, config["interval_minutes"] * 60)
            elif not config["on_change"]:
                current = None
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
    """Load the installed backup's verified code, never a pending release."""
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
        libraries = {"scripts/stock-first-config-backup.py": "lib/config-backup.py",
                     "scripts/stock-first-git-backup.py": "lib/git-backup.py",
                     "scripts/stock-first-backup-formats.py": "lib/formats.py",
                     "scripts/stock-first-entware.py": "lib/entware.py"}
        owned = {e["path"]: e for e in value["features"].get("github-backup", {}).get("owned_paths", [])}
        paths = {name: "features/github-backup/" + path for name, path in libraries.items()}
        if any(path in owned for path in paths.values()):
            if not all(path in owned for path in paths.values()):
                raise RuntimeError("Installed backup support is incomplete.")
            if relative in paths:
                path = paths[relative]
                absolute = os.path.join(root, *path.split("/"))
                core.reject_symlink_components(absolute)
                core.secure_file(absolute)
                if core._registry_entry(root, path) != owned[path]:
                    raise RuntimeError("Installed backup support differs from ownership.")
                return load(absolute, "sf_" + relative.replace("/", "_"))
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
    formats = component("scripts/stock-first-backup-formats.py")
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
        config = read_settings()
        if "mode" in config:
            result = run_backup_v2(root, core, recovery, backup, git, entware, baseline, formats)
            if any("unavailable" in str(v) for v in result.values()):
                raise RemoteError("Remote backup is unavailable.")
        else:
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

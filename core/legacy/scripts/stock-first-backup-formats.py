#!/usr/bin/env python3
"""Bounded, reviewable configuration exports and interoperable age recovery archives."""

import hashlib
import io
import json
import os
import re
import stat
import subprocess
import zipfile

READABLE = "stock-first-readable-v2"
ENCRYPTED = "stock-first-age-v1"
MAX_FILES = 128
MAX_TEXT = 1024 * 1024
MAX_RECOVERY_FILE = 8 * 1024 * 1024
MAX_TOTAL = 32 * 1024 * 1024
EXTENSIONS = (".cfg", ".conf", ".ini", ".json", ".yaml", ".yml", ".toml", ".gcode")
SENSITIVE_NAME = re.compile(
    r"(?i)(?:^|[._ /-])(?:secret|secrets|password|passwd|credential|credentials|"
    r"token|private|identity|apikey|api_key|key|auth|oauth|ssh|id_rsa|id_ed25519)(?:$|[._ /-])")
SENSITIVE_CONTENT = re.compile(
    r"(?i)(?:-----BEGIN [^-]*PRIVATE KEY-----|github_pat_|gh[pousr]_[A-Za-z0-9]|"
    r"AKIA[A-Z0-9]{16}|https?://[^/\s:@]+:[^/\s@]+@|"
    r"\b[A-Z0-9_]*(?:password|passwd|passphrase|secret|token|credentials?|authorization|"
    r"api[_ -]?key|private[_ -]?key|access[_ -]?key)[A-Z0-9_]*[\"']?\s*[:=])")
LONG_VALUE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z0-9_+/=-]{40,}(?![A-Za-z0-9_])")
RECIPIENT = re.compile(r"age1[023456789acdefghjklmnpqrstuvwxyz]{58}\Z")


def safe_path(path):
    return (isinstance(path, str) and len(path) <= 240 and
            all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,95}", p) and
                p not in (".", "..") and not SENSITIVE_NAME.search(p)
                for p in path.split("/")) and path.lower().endswith(EXTENSIONS))


def inspect_text(path, data):
    """Conservative screening. User review is still required for readable files."""
    if not safe_path(path):
        return "unsupported or sensitive filename"
    if not isinstance(data, bytes) or len(data) > MAX_TEXT:
        return "file exceeds the text review limit"
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return "not UTF-8 text"
    if any(ord(c) < 32 and c not in "\r\n\t" for c in text):
        return "binary or control characters"
    if SENSITIVE_CONTENT.search(text) or LONG_VALUE.search(text):
        return "possible credential or private key"
    return None


def safe_recovery_path(path):
    """Allow configuration secrets by name only inside authenticated encryption."""
    return (isinstance(path, str) and len(path) <= 240 and
            all(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,95}", p) and p not in (".", "..")
                and not re.search(r"(?i)(?:^|[._ /-])(?:github|ssh|private|identity|key|token|credentials?|auth)(?:$|[._ /-])", p)
                for p in path.split("/")) and path.lower().endswith(EXTENSIONS + (".txt", ".csv", ".xml")))


def inspect_recovery_text(path, data):
    """Exclude keys and tokens even from encrypted exports. Password settings may be encrypted."""
    if not safe_recovery_path(path) or not isinstance(data, bytes) or len(data) > MAX_RECOVERY_FILE:
        return "unsupported name or size"
    try:
        text = data.decode("utf-8")
    except UnicodeError:
        return "not UTF-8 text"
    if any(ord(c) < 32 and c not in "\r\n\t" for c in text):
        return "binary or control characters"
    # Never include authentication material, even in an encrypted archive.
    if re.search(r"(?i)github|-----BEGIN [^-]*PRIVATE KEY-----|github_pat_|gh[pousr]_|"
                 r"\b(?:token|authorization|private[_ -]?key|api[_ -]?key|access[_ -]?key|credentials?)"
                 r"[\"']?\s*[:=]|https?://[^/\s:@]+:[^/\s@]+@", text) or LONG_VALUE.search(text):
        return "possible key, token or repository credential"
    return None


def scan_archive(path, backup, encrypted=False):
    """Read the verified Option 19 archive. Excluded contents never leave this process."""
    files, excluded = {}, {}
    with zipfile.ZipFile(path) as archive:
        manifest_bytes = archive.read("manifest.json")
        manifest = json.loads(manifest_bytes)
        if manifest.get("schema") != 1 or not isinstance(manifest.get("entries"), dict):
            raise ValueError("Invalid local configuration archive.")
        backup._verify_archive(path, manifest["entries"], manifest_bytes)
        for name, entry in sorted(manifest["entries"].items()):
            if entry["kind"] != "file":
                continue
            if not (safe_recovery_path if encrypted else safe_path)(name):
                excluded[name] = "unsupported or sensitive filename"
                continue
            if entry["size"] > (MAX_RECOVERY_FILE if encrypted else MAX_TEXT):
                excluded[name] = "file exceeds the text review limit"
                continue
            data = archive.read("config/" + name)
            reason = (inspect_recovery_text if encrypted else inspect_text)(name, data)
            if reason:
                excluded[name] = reason
            else:
                files[name] = data
    return files, excluded


def select_files(files, selection, limit=MAX_FILES, encrypted=False):
    valid_path = safe_recovery_path if encrypted else safe_path
    if (not isinstance(selection, list) or not 1 <= len(selection) <= limit
            or len(set(selection)) != len(selection) or any(not valid_path(p) for p in selection)):
        raise ValueError("Choose distinct supported configuration files.")
    if any(p not in files for p in selection):
        raise ValueError("A selected file is missing or now fails the sensitive-content check.")
    chosen = {p: files[p] for p in sorted(selection)}
    if sum(map(len, chosen.values())) > MAX_TOTAL:
        raise ValueError("The selection exceeds the backup limit.")
    return chosen


def readable_manifest(files):
    if not isinstance(files, dict) or not 1 <= len(files) <= MAX_FILES:
        raise ValueError("Invalid readable backup.")
    result = {}
    for path, data in sorted(files.items()):
        if inspect_text(path, data):
            raise ValueError("A file fails the sensitive-content check.")
        result[path] = {"size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                        "git_sha": git_blob(data)}
    if sum(e["size"] for e in result.values()) > MAX_TOTAL:
        raise ValueError("Readable backup exceeds the size limit.")
    return {"format": READABLE, "files": result}


def git_blob(data):
    return hashlib.sha1(("blob {}\0".format(len(data))).encode() + data).hexdigest()


def validate_manifest(manifest):
    if (not isinstance(manifest, dict) or set(manifest) != {"format", "files"} or
            manifest["format"] != READABLE or not isinstance(manifest["files"], dict) or
            not 1 <= len(manifest["files"]) <= MAX_FILES):
        raise ValueError("Unsupported readable backup manifest.")
    total = 0
    for path, item in manifest["files"].items():
        if (not safe_path(path) or not isinstance(item, dict) or
                set(item) != {"size", "sha256", "git_sha"} or type(item["size"]) is not int or
                not 0 <= item["size"] <= MAX_TEXT or
                not re.fullmatch(r"[0-9a-f]{64}", str(item["sha256"])) or
                not re.fullmatch(r"[0-9a-f]{40}", str(item["git_sha"]))):
            raise ValueError("Invalid readable backup entry.")
        total += item["size"]
    if total > MAX_TOTAL:
        raise ValueError("Readable backup exceeds the size limit.")
    return manifest


def recovery_archive(files, backup, encrypted=False):
    """Create the same verified ZIP layout consumed by Option 20."""
    if not files or len(files) > backup.MAX_ENTRIES or sum(map(len, files.values())) > MAX_TOTAL:
        raise ValueError("No supported recovery files or recovery size exceeds the limit.")
    entries = {}
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
        for path, data in sorted(files.items()):
            if (inspect_recovery_text if encrypted else inspect_text)(path, data):
                raise ValueError("A recovery file fails the sensitive-content check.")
            entries[path] = {"kind": "file", "mode": 0o600, "uid": 0, "gid": 0,
                             "mtime_ns": 0, "size": len(data),
                             "sha256": hashlib.sha256(data).hexdigest()}
            info = zipfile.ZipInfo("config/" + path, (1980, 1, 1, 0, 0, 0))
            archive.writestr(info, data)
        manifest = backup._canonical({"schema": 1, "entries": entries})
        archive.writestr(zipfile.ZipInfo("manifest.json", (1980, 1, 1, 0, 0, 0)), manifest)
    output.seek(0)
    backup._verify_archive(output, entries, manifest)
    return output.getvalue()


def scan_directory(path, backup, encrypted=False):
    """List reviewable files without following links or displaying their contents."""
    root = backup._open_directory(path)
    try:
        inventory, _size = backup._inventory(root)
        files, excluded = {}, {}
        for name, (kind, identity) in sorted(inventory.items()):
            if kind != "file":
                continue
            maximum = MAX_RECOVERY_FILE if encrypted else MAX_TEXT
            if not (safe_recovery_path if encrypted else safe_path)(name) or identity[6] > maximum:
                excluded[name] = "unsupported name or size"
                continue
            fd = backup._open_file(root, name)
            try:
                if (backup._identity(os.fstat(fd)) != identity or
                        backup._mount_id(fd) != backup._mount_id(root)):
                    raise ValueError("Configuration changed during review.")
                chunks = []
                remaining = maximum + 1
                while remaining:
                    chunk = os.read(fd, min(65536, remaining))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    remaining -= len(chunk)
                data = b"".join(chunks)
                if backup._identity(os.fstat(fd)) != identity or len(data) != identity[6]:
                    raise ValueError("Configuration changed during review.")
            finally:
                os.close(fd)
            reason = (inspect_recovery_text if encrypted else inspect_text)(name, data)
            if reason:
                excluded[name] = reason
            else:
                files[name] = data
        if backup._inventory(root)[0] != inventory:
            raise ValueError("Configuration changed during review.")
        return files, excluded
    finally:
        os.close(root)


def recipient(value):
    if not isinstance(value, str) or not RECIPIENT.fullmatch(value):
        raise ValueError("Enter a native age X25519 public recipient (age1...).")
    return value


def encrypt(data, public_recipient, executable, run=subprocess.run):
    recipient(public_recipient)
    if len(data) > MAX_TOTAL + 2 * 1024 * 1024:
        raise ValueError("Recovery archive exceeds the size limit.")
    try:
        result = run([executable, "-r", public_recipient], input=data, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("The verified age encryption utility did not complete.") from None
    if result.returncode or not result.stdout.startswith(b"age-encryption.org/v1\n"):
        raise ValueError("Age encryption failed. Check the public recipient.")
    return result.stdout


def decrypt(data, identity_path, executable, run=subprocess.run):
    """Use a user-provided local identity without copying it or placing it in argv."""
    if (not os.path.isabs(identity_path) or os.path.realpath(identity_path) != identity_path or
            not data.startswith(b"age-encryption.org/v1\n") or len(data) > MAX_TOTAL + 3 * 1024 * 1024):
        raise ValueError("Invalid encrypted backup or identity path.")
    fd = os.open(identity_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != 0 or
                stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 16384):
            raise ValueError("The local age identity must be a root-only regular file.")
        try:
            result = run([executable, "-d", "-i", "/proc/self/fd/" + str(fd)],
                         input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         pass_fds=(fd,), timeout=60, check=False)
        except (OSError, subprocess.TimeoutExpired):
            raise ValueError("The verified age decryption utility did not complete.") from None
        if result.returncode or len(result.stdout) > MAX_TOTAL + 2 * 1024 * 1024:
            raise ValueError("Age could not authenticate this backup with the supplied identity.")
        return result.stdout
    finally:
        os.close(fd)


def archive_files(data, backup):
    """Validate a decrypted archive without extracting paths to the filesystem."""
    if len(data) > MAX_TOTAL + 2 * 1024 * 1024:
        raise ValueError("Recovery archive exceeds the size limit.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        names = {i.filename for i in infos}
        if ("manifest.json" not in names or len(infos) > backup.MAX_ENTRIES + 1 or len(names) != len(infos)
                or any(i.compress_type != zipfile.ZIP_STORED or i.file_size > MAX_RECOVERY_FILE
                       for i in infos if i.filename != "manifest.json")
                or archive.getinfo("manifest.json").file_size > 2 * 1024 * 1024
                or archive.getinfo("manifest.json").compress_type != zipfile.ZIP_STORED):
            raise ValueError("Invalid recovery archive entries.")
        manifest_bytes = archive.read("manifest.json")
        if len(manifest_bytes) > 2 * 1024 * 1024:
            raise ValueError("Recovery manifest exceeds the size limit.")
        manifest = json.loads(manifest_bytes)
        entries = manifest.get("entries")
        if (manifest.get("schema") != 1 or not isinstance(entries, dict) or
                not 1 <= len(entries) <= backup.MAX_ENTRIES):
            raise ValueError("Invalid recovery manifest.")
        total = 0
        for path, item in entries.items():
            if (not safe_recovery_path(path) or not isinstance(item, dict) or item.get("kind") != "file"
                    or type(item.get("size")) is not int or not 0 <= item["size"] <= MAX_RECOVERY_FILE
                    or "config/" + path not in names
                    or archive.getinfo("config/" + path).file_size != item["size"]):
                raise ValueError("Unsupported recovery entry.")
            total += item["size"]
        if total > MAX_TOTAL:
            raise ValueError("Recovery archive exceeds the size limit.")
        backup._verify_archive(io.BytesIO(data), entries, manifest_bytes)
        files = {path: archive.read("config/" + path) for path in entries}
        if any(inspect_recovery_text(path, value) for path, value in files.items()):
            raise ValueError("A recovery file fails the sensitive-content check.")
        return files

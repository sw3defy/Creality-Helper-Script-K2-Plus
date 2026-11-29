"""Disposable Linux publication prototype. No menu or production integration."""
import ctypes
import fcntl
import hashlib
import json
import os
import stat
from contextlib import contextmanager
from pathlib import Path

from moonraker_transaction import atomic_replace, snapshot, sync_directory


def move_without_clobber(source, destination):
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise RuntimeError("No Linux no-clobber directory rename available")
    if rename(-100, os.fsencode(source), -100, os.fsencode(destination), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def fingerprint_tree(root):
    try:
        st = root.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISDIR(st.st_mode):
        raise RuntimeError("Unexpected tree type: " + str(root))

    def metadata(value):
        return [value.st_dev, value.st_ino, stat.S_IMODE(value.st_mode), value.st_uid, value.st_gid]

    def entries(directory):
        before = directory.lstat()
        if not stat.S_ISDIR(before.st_mode):
            raise RuntimeError("Unexpected directory type: " + str(directory))
        result = [[directory.relative_to(root).as_posix(), "dir", metadata(before)]]
        for path in sorted(directory.iterdir()):
            info = path.lstat()
            if stat.S_ISDIR(info.st_mode):
                result.extend(entries(path))
            elif stat.S_ISREG(info.st_mode):
                data, info = snapshot(path)
                if info.st_nlink != 1:
                    raise RuntimeError("Unexpected hard-linked file: " + str(path))
                result.append([path.relative_to(root).as_posix(), "file",
                               metadata(info), hashlib.sha256(data).hexdigest()])
            else:
                raise RuntimeError("Unexpected path type: " + str(path))
        after = directory.lstat()
        if (before.st_dev, before.st_ino, before.st_ctime_ns) != (after.st_dev, after.st_ino, after.st_ctime_ns):
            raise RuntimeError("Tree changed while reading: " + str(directory))
        return result

    payload = json.dumps(entries(root), separators=(",", ":")).encode()
    if metadata(root.lstat()) != metadata(st):
        raise RuntimeError("Tree identity changed while reading: " + str(root))
    return [st.st_dev, st.st_ino, hashlib.sha256(payload).hexdigest()]


class MainsailFixtureTransaction:
    def __init__(self, root, move=move_without_clobber):
        self.root = Path(root).resolve(strict=True)
        self.target = self.root / "active"
        self.stage = self.root / "candidate"
        self.backup = self.root / "original-backup"
        self.evidence = self.root / "candidate-evidence"
        self.journal = self.root / "review-journal"
        self.move = move

    @contextmanager
    def locked(self):
        fd = os.open(self.root / "publication.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise RuntimeError("Unexpected publication lock")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def move_verified(self, source, destination, expected):
        if fingerprint_tree(source) != expected:
            raise RuntimeError("Source ownership or content changed: " + str(source))
        self.move(source, destination)
        sync_directory(self.root)
        if fingerprint_tree(destination) != expected:
            raise RuntimeError("Unexpected tree after rename: " + str(destination))

    def record(self, name):
        atomic_replace(self.journal / name, b"verified\n", create=True)

    def commit(self, check_candidate, check_original):
        with self.locked():
            if self.journal.exists() or self.journal.is_symlink():
                raise RuntimeError("Existing publication journal at " + str(self.journal))
            original = fingerprint_tree(self.target)
            candidate = fingerprint_tree(self.stage)
            if (original is None or candidate is None or original == candidate
                    or fingerprint_tree(self.backup) is not None or fingerprint_tree(self.evidence) is not None):
                raise RuntimeError("Unrecognized initial publication layout")
            self.journal.mkdir(mode=0o700)
            sync_directory(self.root)
            manifest = {"original": original, "candidate": candidate}
            atomic_replace(self.journal / "manifest.json", json.dumps(manifest).encode(), create=True)
            try:
                self.move_verified(self.target, self.backup, original)
                self.move_verified(self.stage, self.target, candidate)
                check_candidate()
                if self.state() != (candidate, None, original, None):
                    raise RuntimeError("Published state changed during health check")
            except Exception as activation_error:
                try:
                    self.restore(manifest, check_original)
                except Exception as rollback_error:
                    raise self.review_error(rollback_error) from activation_error
                raise
            self.record("COMMITTED")

    def state(self):
        return tuple(fingerprint_tree(path) for path in (self.target, self.stage, self.backup, self.evidence))

    def review_error(self, error):
        paths = (self.target, self.stage, self.backup, self.evidence, self.journal)
        return RuntimeError("Manual review required (" + str(error) + "). Preserve: " + ", ".join(map(str, paths)))

    def restore(self, manifest, check_original):
        original = manifest["original"]
        candidate = manifest["candidate"]
        existing = self.state()
        if existing == (candidate, None, original, None):
            self.move_verified(self.target, self.evidence, candidate)
            existing = (None, None, original, candidate)
        if existing in ((None, candidate, original, None), (None, None, original, candidate)):
            self.move_verified(self.backup, self.target, original)
            existing = (original, existing[1], None, existing[3])
        if existing not in ((original, candidate, None, None), (original, None, None, candidate)):
            raise RuntimeError("Ambiguous ownership or independently changed UI tree")
        check_original()
        if self.state() != existing:
            raise RuntimeError("Restored state changed during health check")
        self.record("ROLLED_BACK")

    def recover(self, check_original):
        with self.locked():
            try:
                if self.journal.is_symlink() or any((self.journal / marker).exists()
                                                    or (self.journal / marker).is_symlink()
                                                    for marker in ("COMMITTED", "ROLLED_BACK")):
                    raise RuntimeError("Journal is closed or unexpected")
                manifest = json.loads(snapshot(self.journal / "manifest.json")[0])
                if set(manifest) != {"original", "candidate"}:
                    raise RuntimeError("Invalid fixture journal")
                self.restore(manifest, check_original)
            except Exception as error:
                raise self.review_error(error) from error

"""Disposable Linux publication prototype. No menu or production integration."""
import ctypes
import fcntl
import hashlib
import json
import os
import stat
import tempfile
from contextlib import contextmanager
from pathlib import Path

from moonraker_transaction import snapshot, sync_directory


def move_without_clobber(source, destination):
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise RuntimeError("No Linux no-clobber directory rename available")
    if rename(-100, os.fsencode(source), -100, os.fsencode(destination), 1):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def fingerprint_tree(root, durable=False):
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
                if durable:
                    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                    try:
                        opened = os.fstat(fd)
                        if (opened.st_dev, opened.st_ino, opened.st_ctime_ns) != (
                                info.st_dev, info.st_ino, info.st_ctime_ns):
                            raise RuntimeError("File changed before sync: " + str(path))
                        os.fsync(fd)
                    finally:
                        os.close(fd)
                result.append([path.relative_to(root).as_posix(), "file",
                               metadata(info), hashlib.sha256(data).hexdigest()])
            else:
                raise RuntimeError("Unexpected path type: " + str(path))
        if durable:
            sync_directory(directory)
        after = directory.lstat()
        if (before.st_dev, before.st_ino, before.st_ctime_ns) != (after.st_dev, after.st_ino, after.st_ctime_ns):
            raise RuntimeError("Tree changed while reading: " + str(directory))
        return result

    payload = json.dumps(entries(root), separators=(",", ":")).encode()
    if metadata(root.lstat()) != metadata(st):
        raise RuntimeError("Tree identity changed while reading: " + str(root))
    return [st.st_dev, st.st_ino, hashlib.sha256(payload).hexdigest()]


class MainsailFixtureTransaction:
    """Durable intent precedes both moves. An open journal rolls back by tree identity.

    The root's parent must already be reachable durably. Commit syncs both trees,
    the root, and its parent before publishing intent or moving either tree.
    Terminal markers are written only after health verification and layout sync.
    Recovery validates closed journals without moving trees or rerunning health checks.
    An empty journal permits recovery to return only with an untouched layout shape.
    It remains on disk for review and still blocks a new commit.
    """

    def __init__(self, root, move=move_without_clobber, checkpoint=lambda point: None,
                 sync=sync_directory):
        self.root = Path(root).resolve(strict=True)
        self.target = self.root / "active"
        self.stage = self.root / "candidate"
        self.backup = self.root / "original-backup"
        self.evidence = self.root / "candidate-evidence"
        self.journal = self.root / "review-journal"
        self.move = move
        self.checkpoint = checkpoint
        self.sync = sync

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

    def move_verified(self, source, destination, expected, publication=None):
        if fingerprint_tree(source) != expected:
            raise RuntimeError("Source ownership or content changed: " + str(source))
        if publication:
            self.checkpoint(publication + ":before-rename")
        self.move(source, destination)
        if publication:
            self.checkpoint(publication + ":after-rename")
        self.sync(self.root)
        if publication:
            self.checkpoint(publication + ":after-directory-sync")
        if fingerprint_tree(destination) != expected:
            raise RuntimeError("Unexpected tree after rename: " + str(destination))

    def record(self, name, data=b"verified\n"):
        self.checkpoint(name + ":before-write")
        # An interrupted scratch write has no authority and stays outside the journal.
        with tempfile.NamedTemporaryFile(dir=self.root, prefix=".journal-write-", delete=False) as scratch:
            path = Path(scratch.name)
            try:
                scratch.write(data)
                scratch.flush()
                os.fsync(scratch.fileno())
                self.checkpoint(name + ":before-publish")
                move_without_clobber(path, self.journal / name)
            finally:
                path.unlink(missing_ok=True)
        self.checkpoint(name + ":before-directory-sync")
        self.sync(self.journal)
        self.checkpoint(name + ":after-journal-sync")
        self.sync(self.root)
        self.checkpoint(name + ":after-directory-sync")

    def commit(self, check_candidate, check_original):
        with self.locked():
            if self.journal.exists() or self.journal.is_symlink():
                raise RuntimeError("Existing publication journal at " + str(self.journal))
            original = fingerprint_tree(self.target, durable=True)
            candidate = fingerprint_tree(self.stage, durable=True)
            if (original is None or candidate is None or original == candidate
                    or fingerprint_tree(self.backup) is not None or fingerprint_tree(self.evidence) is not None):
                raise RuntimeError("Unrecognized initial publication layout")
            self.sync(self.root)
            sync_directory(self.root.parent)
            self.journal.mkdir(mode=0o700)
            self.checkpoint("journal:before-directory-sync")
            self.sync(self.root)
            self.checkpoint("journal:after-directory-sync")
            manifest = {"original": original, "candidate": candidate}
            self.record("manifest.json", json.dumps(manifest).encode())
            try:
                self.move_verified(self.target, self.backup, original, "backup")
                self.move_verified(self.stage, self.target, candidate, "publish")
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
        self.sync(self.root)
        self.record("ROLLED_BACK")

    def recover(self, check_original):
        with self.locked():
            try:
                if self.journal.is_symlink():
                    raise RuntimeError("Unexpected publication journal")
                names = {path.name for path in self.journal.iterdir()} if self.journal.exists() else set()
                if not names:
                    # Intent was never published. No move is authorized by this layout.
                    active, staged, backup, evidence = self.state()
                    if active is not None and staged is not None and backup is None and evidence is None:
                        return
                    raise RuntimeError("Missing publication intent for changed layout")
                if names not in ({"manifest.json"}, {"manifest.json", "COMMITTED"},
                                 {"manifest.json", "ROLLED_BACK"}):
                    raise RuntimeError("Unexpected publication journal entries")
                manifest = json.loads(snapshot(self.journal / "manifest.json")[0])
                if not isinstance(manifest, dict) or set(manifest) != {"original", "candidate"}:
                    raise RuntimeError("Invalid fixture journal")
                original, candidate = manifest["original"], manifest["candidate"]
                for identity in (original, candidate):
                    if (not isinstance(identity, list) or len(identity) != 3
                            or any(type(value) is not int or value < 0 for value in identity[:2])
                            or not isinstance(identity[2], str) or len(identity[2]) != 64
                            or any(char not in "0123456789abcdef" for char in identity[2])):
                        raise RuntimeError("Invalid fixture tree identity")
                if original == candidate:
                    raise RuntimeError("Duplicate fixture tree identity")
                if names == {"manifest.json"}:
                    self.restore(manifest, check_original)
                    return
                marker = (names - {"manifest.json"}).pop()
                allowed = ((candidate, None, original, None),) if marker == "COMMITTED" else (
                    (original, candidate, None, None), (original, None, None, candidate))
                if snapshot(self.journal / marker)[0] != b"verified\n" or self.state() not in allowed:
                    raise RuntimeError("Terminal journal does not match verified layout")
                self.sync(self.journal)
            except Exception as error:
                raise self.review_error(error) from error

"""Reversible file transaction for the optional timelapse component.

Not a deployment entry point. The caller must establish the native component
path, loaded configuration, bytecode policy, independent recovery and service
reload procedure before using this transaction. No service is controlled here.
"""

import base64
import contextlib
import fcntl
import hashlib
import json
import os
import stat
import tempfile


BLOCK = b"\n# BEGIN STOCK-FIRST TIMELAPSE v1\n[timelapse]\n# END STOCK-FIRST TIMELAPSE v1\n"
LIMIT = 2 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def _parent(path, private=False):
    if not os.path.isabs(path) or os.path.normpath(path) != path:
        raise ValueError("An exact absolute path is required")
    parent = os.path.dirname(path)
    if os.path.realpath(parent) != parent:
        raise ValueError("Symlink in transaction path")
    info = os.lstat(parent)
    mask = 0o077 if private else 0o022
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & mask:
        raise ValueError("Unsafe transaction directory")
    return parent


def _sync(directory):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _read(path, limit, private=False):
    _parent(path, private)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or
                before.st_uid != os.geteuid() or before.st_mode & (0o077 if private else 0o022)
                or before.st_size > limit):
            raise ValueError("Unsafe transaction file")
        data = stream.read(limit + 1)
        after = os.fstat(stream.fileno())
        if (len(data) > limit or (before.st_ino, before.st_size, before.st_mtime_ns,
                before.st_ctime_ns) != (after.st_ino, after.st_size, after.st_mtime_ns,
                                      after.st_ctime_ns)):
            raise ValueError("Transaction file changed while reading")
    return data, before


def _attrs(path):
    if not all(hasattr(os, name) for name in ("listxattr", "getxattr", "setxattr")):
        raise ValueError("Extended attributes cannot be preserved")
    return {name: base64.b64encode(os.getxattr(path, name)).decode("ascii")
            for name in sorted(os.listxattr(path))}


def _replace(path, data, metadata=None, restore_times=False, temporary=None):
    directory = _parent(path, private=metadata is None)
    if temporary is None:
        fd, temporary = tempfile.mkstemp(prefix=".stock-first-timelapse-", dir=directory)
    else:
        if os.path.dirname(temporary) != directory:
            raise ValueError("Transaction staging must share the destination directory")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            if metadata is not None:
                os.fchown(stream.fileno(), metadata["uid"], metadata["gid"])
                os.fchmod(stream.fileno(), metadata["mode"])
                for name, value in metadata["attrs"].items():
                    os.setxattr(temporary, name, base64.b64decode(value, validate=True))
                if restore_times:
                    os.utime(temporary, ns=(metadata["atime_ns"], metadata["mtime_ns"]))
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class FileTransaction:
    """Keep the original receipt until removal; recover incomplete writes only."""

    def __init__(self, config, module, source, journal):
        self.config, self.module, self.source, self.journal = config, module, source, journal
        self.temporary = config + ".stock-first-timelapse.tmp"
        if len({config, module, source, journal}) != 4 or os.path.basename(module) != "timelapse.py":
            raise ValueError("Unexpected timelapse paths")
        for path in (config, module, source):
            _parent(path)
        _parent(journal, private=True)

    @contextlib.contextmanager
    def _lock(self):
        path = self.journal + ".lock"
        _parent(path, private=True)
        fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                    info.st_uid != os.geteuid() or info.st_mode & 0o077):
                raise ValueError("Unsafe timelapse lock")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def _save(self, receipt):
        _replace(self.journal, json.dumps(receipt, sort_keys=True).encode("utf-8"))

    def _load(self):
        raw, _ = _read(self.journal, 2 * LIMIT, private=True)
        receipt = json.loads(raw)
        if (set(receipt) != {"schema", "state", "config", "module", "source", "original",
                            "original_sha256", "routed_sha256", "source_sha256", "metadata"}
                or receipt["schema"] != 1 or receipt["state"] not in (
                    "prepared", "staged", "installed", "removing", "restored")
                or (receipt["config"], receipt["module"], receipt["source"]) !=
                   (self.config, self.module, self.source)):
            raise ValueError("Unexpected timelapse receipt")
        original = base64.b64decode(receipt["original"], validate=True)
        if (len(original) > LIMIT or digest(original) != receipt["original_sha256"] or
                digest(original + BLOCK) != receipt["routed_sha256"]):
            raise ValueError("Timelapse receipt identity mismatch")
        meta = receipt["metadata"]
        if (set(meta) != {"uid", "gid", "mode", "atime_ns", "mtime_ns", "attrs"} or
                any(type(meta[k]) is not int or meta[k] < 0
                    for k in ("uid", "gid", "mode", "atime_ns", "mtime_ns")) or
                meta["uid"] != os.geteuid() or meta["mode"] & ~0o777 or
                not isinstance(meta["attrs"], dict)):
            raise ValueError("Unsafe timelapse receipt metadata")
        return receipt, original

    def _state(self, receipt, original):
        data, info = _read(self.config, LIMIT + len(BLOCK))
        meta = receipt["metadata"]
        if (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (
                meta["uid"], meta["gid"], meta["mode"]) or _attrs(self.config) != meta["attrs"]:
            raise ValueError("Native timelapse configuration metadata changed")
        if data not in (original, original + BLOCK):
            raise ValueError("Native timelapse configuration changed outside the transaction")
        if os.path.lexists(self.module):
            info = os.lstat(self.module)
            if (not stat.S_ISLNK(info.st_mode) or info.st_uid != os.geteuid() or
                    info.st_nlink != 1 or os.readlink(self.module) != self.source):
                raise ValueError("Native timelapse module is not the registered link")
            source, _ = _read(self.source, LIMIT)
            if digest(source) != receipt["source_sha256"]:
                raise ValueError("Timelapse component source changed")
            linked = True
        else:
            linked = False
        return data == original + BLOCK, linked

    def _restore(self, receipt, original):
        # A power loss can leave the exact, partially written native-file stage.
        # Never remove an unrecognized file or a stage outside an interrupted write.
        if os.path.lexists(self.temporary):
            if receipt["state"] not in ("prepared", "removing"):
                raise ValueError("Unexpected timelapse staging file")
            staged, _ = _read(self.temporary, LIMIT + len(BLOCK))
            if not (original + BLOCK).startswith(staged):
                raise ValueError("Unrecognized timelapse staging content")
            os.unlink(self.temporary)
            _sync(os.path.dirname(self.temporary))
        routed, linked = self._state(receipt, original)
        if routed:
            _replace(self.config, original, receipt["metadata"], restore_times=True,
                     temporary=self.temporary)
        if linked:
            os.unlink(self.module)
            _sync(os.path.dirname(self.module))
        if self._state(receipt, original) != (False, False):
            raise ValueError("Timelapse restoration could not be verified")
        meta = receipt["metadata"]
        os.utime(self.config, ns=(meta["atime_ns"], meta["mtime_ns"]))
        fd = os.open(self.config, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        receipt["state"] = "restored"
        self._save(receipt)

    def install(self, expected_config_sha256, expected_source_sha256, *,
                native_section_absent, bytecode_disabled, recovery_ready):
        # These are live preconditions established by the future deployment
        # controller, not permission to change a printer.
        if not (native_section_absent is True and bytecode_disabled is True and recovery_ready is True):
            raise ValueError("Native loader and independent recovery prerequisites are unverified")
        with self._lock():
            if (os.path.lexists(self.journal) or os.path.lexists(self.module) or
                    os.path.lexists(self.temporary)):
                raise ValueError("Existing timelapse resource or transaction")
            original, info = _read(self.config, LIMIT)
            source, _ = _read(self.source, LIMIT)
            if digest(original) != expected_config_sha256 or digest(source) != expected_source_sha256:
                raise ValueError("Timelapse input identity changed")
            if b"[timelapse]" in original.lower() or b"STOCK-FIRST TIMELAPSE" in original.upper():
                raise ValueError("Native timelapse section already exists")
            meta = {"uid": info.st_uid, "gid": info.st_gid, "mode": stat.S_IMODE(info.st_mode),
                    "atime_ns": info.st_atime_ns, "mtime_ns": info.st_mtime_ns,
                    "attrs": _attrs(self.config)}
            receipt = {"schema": 1, "state": "prepared", "config": self.config,
                       "module": self.module, "source": self.source,
                       "original": base64.b64encode(original).decode("ascii"),
                       "original_sha256": digest(original), "routed_sha256": digest(original + BLOCK),
                       "source_sha256": digest(source), "metadata": meta}
            self._save(receipt)
            try:
                os.symlink(self.source, self.module)
                _sync(os.path.dirname(self.module))
                if self._state(receipt, original) != (False, True):
                    raise ValueError("Timelapse configuration changed before publication")
                _replace(self.config, original + BLOCK, meta, temporary=self.temporary)
                if self._state(receipt, original) != (True, True):
                    raise ValueError("Timelapse publication could not be verified")
                receipt["state"] = "staged"
                self._save(receipt)
            except BaseException:
                self._restore(receipt, original)
                raise

    def commit(self, *, native_verified):
        """Commit only after the caller verifies the authorized native reload."""
        if native_verified is not True:
            raise ValueError("Native timelapse readiness is unverified")
        with self._lock():
            receipt, original = self._load()
            if receipt["state"] != "staged" or self._state(receipt, original) != (True, True):
                raise ValueError("Staged timelapse resources do not match")
            receipt["state"] = "installed"
            self._save(receipt)

    def remove(self):
        with self._lock():
            receipt, original = self._load()
            if receipt["state"] != "installed" or self._state(receipt, original) != (True, True):
                raise ValueError("Installed timelapse resources do not match")
            receipt["state"] = "removing"
            self._save(receipt)
            self._restore(receipt, original)

    def rollback(self):
        """Restore an exact staged or installed transaction after activation fails."""
        with self._lock():
            receipt, original = self._load()
            if receipt["state"] not in ("staged", "installed"):
                raise ValueError("No matching timelapse publication to roll back")
            receipt["state"] = "removing"
            self._save(receipt)
            self._restore(receipt, original)

    def finish_restore(self, *, native_verified):
        """Keep the receipt until native operation has been verified restored."""
        if native_verified is not True:
            raise ValueError("Native timelapse removal is unverified")
        with self._lock():
            receipt, original = self._load()
            if receipt["state"] != "restored" or self._state(receipt, original) != (False, False):
                raise ValueError("Restored timelapse resources do not match")
            os.unlink(self.journal)
            _sync(os.path.dirname(self.journal))

    def recover(self):
        with self._lock():
            if not os.path.lexists(self.journal):
                return "no transaction"
            receipt, original = self._load()
            if receipt["state"] == "installed":
                if self._state(receipt, original) != (True, True):
                    raise ValueError("Installed timelapse resources do not match")
                return "installed"
            self._restore(receipt, original)
            return "native verification required"


class LifecycleController:
    """Coordinate a future authorized native reload with the file journal.

    All callbacks must be supplied by the shared controller. In particular,
    authorize must verify the exact approved operation and current live safety
    state before *each* mutation or reload. There is no default shell runner.
    """

    def __init__(self, transaction, authorize, preflight, reload_native, verify_native):
        self.tx = transaction
        self.authorize = authorize
        self.preflight = preflight
        self.reload_native = reload_native
        self.verify_native = verify_native

    def _authorize(self, operation):
        if self.authorize(operation) is not True:
            raise ValueError("Timelapse operation is not authorized: " + operation)

    def _reload(self, operation, expected):
        self._authorize(operation)
        self.reload_native()
        if self.verify_native(expected) is not True:
            raise ValueError("Native Moonraker verification failed")

    def install(self, config_sha256, source_sha256):
        self._authorize("install")
        checks = self.preflight()
        self.tx.install(config_sha256, source_sha256,
                        native_section_absent=checks.get("native_section_absent"),
                        bytecode_disabled=checks.get("bytecode_disabled"),
                        recovery_ready=checks.get("recovery_ready"))
        try:
            self._reload("install-reload", True)
            self.tx.commit(native_verified=True)
        except Exception:
            self._authorize("rollback")
            self.tx.rollback()
            self._reload("rollback-reload", False)
            self.tx.finish_restore(native_verified=True)
            raise

    def remove(self):
        self._authorize("remove")
        self.tx.remove()
        self._reload("remove-reload", False)
        self.tx.finish_restore(native_verified=True)

    def recover(self):
        self._authorize("recover")
        state = self.tx.recover()
        if state == "native verification required":
            self._reload("recovery-reload", False)
            self.tx.finish_restore(native_verified=True)
        elif state == "installed" and self.verify_native(True) is not True:
            raise ValueError("Installed native timelapse is unverified")
        return state

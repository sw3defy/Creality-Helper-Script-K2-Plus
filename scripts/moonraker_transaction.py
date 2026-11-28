"""Transactional file replacement primitives for Moonraker extensions."""
import os
import stat
import tempfile
from pathlib import Path

def file_stamp(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def snapshot(path):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        st = os.fstat(source.fileno())
        if not stat.S_ISREG(st.st_mode):
            raise RuntimeError("Expected regular file: " + str(path))
        data = source.read()
        if file_stamp(st) != file_stamp(path.lstat()):
            raise RuntimeError("File changed while reading: " + str(path))
    return data, st


def atomic_replace(path, data, create=False, expected=None):
    path = Path(path)
    st = None if create else path.lstat()
    if st is not None and not stat.S_ISREG(st.st_mode):
        raise RuntimeError("Expected regular file: " + str(path))
    if expected is not None and file_stamp(st) != file_stamp(expected):
        raise RuntimeError("File changed before replacement: " + str(path))
    fd, name = tempfile.mkstemp(prefix=".helper-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            if st is not None:
                os.fchown(f.fileno(), st.st_uid, st.st_gid)
                os.fchmod(f.fileno(), stat.S_IMODE(st.st_mode))
            f.flush()
            os.fsync(f.fileno())
        if create:
            os.link(name, path)
        else:
            if file_stamp(st) != file_stamp(path.lstat()):
                raise RuntimeError("File changed before replacement: " + str(path))
            os.replace(name, path)
        sync_directory(path.parent)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def sync_directory(path):
    fd = os.open(str(path), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

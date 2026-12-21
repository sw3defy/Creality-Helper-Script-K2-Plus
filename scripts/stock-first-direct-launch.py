#!/usr/bin/env python3
"""Stable, root-owned entry point for verified Git worktrees.

The one-time migration installs this file. Routine updates change only the
private selection receipt and Git worktrees, never this launcher or user data.
"""
import hashlib
import json
import os
import re
import stat
import sys
import types

sys.dont_write_bytecode = True
APP = "/mnt/UDISK/stock-first-helper"
STATE = "/mnt/UDISK/.stock-first-direct"
OWNER = b"stock-first-direct-v1\n"
RECEIPT = "active.json"
_selection = None


def _directory(path):
    if os.path.realpath(path) != os.path.abspath(path):
        raise ValueError("A direct Git path contains a symbolic link.")
    info = os.lstat(path)
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            info.st_mode & 0o022):
        raise ValueError("A direct Git directory is not protected.")


def _read(path, limit, mode=None):
    if os.path.realpath(path) != os.path.abspath(path):
        raise ValueError("A direct Git path contains a symbolic link.")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or before.st_gid != 0 or
                before.st_nlink != 1 or before.st_mode & 0o022 or
                (mode is not None and stat.S_IMODE(before.st_mode) != mode) or
                before.st_size > limit):
            raise ValueError("A direct Git file is not protected.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(before.st_size + 1)
        after = os.fstat(fd)
        stamp = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if len(data) != before.st_size or stamp(before) != stamp(after) or stamp(after) != stamp(os.lstat(path)):
            raise ValueError("A direct Git file changed while being read.")
        return data
    finally:
        os.close(fd)


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate direct Git metadata.")
        result[key] = value
    return result


def _relative(value):
    return (isinstance(value, str) and len(value) <= 300 and
            all(re.fullmatch(r"[A-Za-z0-9_.-]+", part) and part not in (".", "..", ".git")
                for part in value.split("/")))


def selection():
    global _selection
    if _selection is not None:
        return _selection
    _directory(STATE)
    if _read(os.path.join(STATE, "owner"), 100, 0o600) != OWNER:
        raise ValueError("The direct Git directory is not owned by Helper Script.")
    value = json.loads(_read(os.path.join(STATE, RECEIPT), 1024 * 1024, 0o600),
                       object_pairs_hook=_unique)
    if not isinstance(value, dict) or set(value) != {"schema", "components", "previous"} or value["schema"] != 1:
        raise ValueError("Invalid direct Git selection.")
    for group in ("components", "previous"):
        if not isinstance(value[group], dict):
            raise ValueError("Invalid direct Git components.")
        for component, record in value[group].items():
            if (not re.fullmatch(r"core|[a-z][a-z-]*", component) or
                    not isinstance(record, dict) or set(record) != {"commit", "version", "files"} or
                    not re.fullmatch(r"[0-9a-f]{40}", record["commit"]) or
                    not isinstance(record["version"], str) or not isinstance(record["files"], dict)):
                raise ValueError("Invalid direct Git component.")
            for target, entry in record["files"].items():
                if (not _relative(target) or not target.startswith(("bin/", "scripts/", "references/")) or
                        not isinstance(entry, dict) or set(entry) != {"path", "sha256"} or
                        not _relative(entry["path"]) or
                        not entry["path"].startswith(("scripts/", "features/", "tools/", "moonraker-candidate/", "core/legacy/")) or
                        not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"])):
                    raise ValueError("Invalid direct Git file identity.")
    if "core" not in value["components"]:
        raise ValueError("The direct Git core is missing.")
    _selection = value
    return value


def component_path(component, target):
    record = selection()["components"].get(component)
    if not record or target not in record["files"]:
        return None
    entry = record["files"][target]
    root = os.path.join(STATE, component)
    _directory(root)
    path = os.path.join(root, *entry["path"].split("/"))
    data = _read(path, 64 * 1024 * 1024)
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError("A selected Git component differs from its approved release.")
    return path


def core_path(target):
    return component_path("core", target)


def resolve_path(path):
    path = os.path.abspath(path)
    if path.startswith(APP + os.sep):
        target = os.path.relpath(path, APP).replace(os.sep, "/")
        # A feature's explicit module path selects only that feature's overlay.
        match = re.fullmatch(r"features/module-([a-z][a-z-]*)/files/(.+)", target)
        return component_path(match.group(1), match.group(2)) if match else core_path(target)
    return None


def read_selected(path):
    """Verify a logical or already-resolved selected source at point of use."""
    resolved = resolve_path(path) or os.path.abspath(path)
    state = selection()
    for component, record in state["components"].items():
        root = os.path.join(STATE, component)
        if not resolved.startswith(root + os.sep):
            continue
        relative = os.path.relpath(resolved, root).replace(os.sep, "/")
        entries = [e for e in record["files"].values() if e["path"] == relative]
        if not entries:
            raise ValueError("The selected source is not in the release.")
        data = _read(resolved, 64 * 1024 * 1024)
        if hashlib.sha256(data).hexdigest() != entries[0]["sha256"]:
            raise ValueError("The selected source differs from its approved release.")
        return resolved, data
    return None


def load(path, name):
    selected = read_selected(path)
    if selected is None:
        return None
    resolved, data = selected
    module = types.ModuleType(name)
    module.__file__ = path if os.path.abspath(path).startswith(APP + os.sep) else resolved
    exec(compile(data, module.__file__, "exec", dont_inherit=True), module.__dict__)
    return module


def _installed_module(relative, name):
    """Load only the one-time migration's registered, independent support."""
    registry = json.loads(_read(os.path.join(APP, "ownership-registry.json"), 16 * 1024 * 1024, 0o600),
                          object_pairs_hook=_unique)
    entries = registry["features"]["stock-first-core"]["owned_paths"]
    matches = [entry for entry in entries if entry["path"] == relative]
    if len(matches) != 1:
        raise ValueError("The independent migration support is not registered.")
    path = os.path.join(APP, *relative.split("/"))
    data = _read(path, 64 * 1024 * 1024, 0o700)
    if hashlib.sha256(data).hexdigest() != matches[0]["sha256"]:
        raise ValueError("The independent migration support failed verification.")
    module = types.ModuleType(name)
    module.__file__ = path
    exec(compile(data, path, "exec", dont_inherit=True), module.__dict__)
    return module


def recover():
    core = _installed_module("bin/stock-first-bootstrap.py", "stock_first_recovery_core")
    updates = _installed_module("scripts/stock-first-git-updates.py", "stock_first_recovery_git")
    direct = _installed_module("scripts/stock-first-direct.py", "stock_first_recovery_direct")
    recovery = _installed_module("scripts/stock-first-recovery.py", "stock_first_recovery")
    runtime_module = _installed_module("scripts/stock-first-git-runtime.py", "stock_first_recovery_runtime")
    registry = core.load_json_unique(os.path.join(APP, core.REGISTRY_NAME))
    core.validate_registry_data(registry, APP, verify_files=False)
    runtime = runtime_module.installed(core, APP, registry)
    if not runtime:
        raise ValueError("The verified Git runtime is unavailable.")
    store = direct.DirectStore(core, updates, STATE, runtime)
    library = _installed_module("scripts/stock-first-modular.py", "stock_first_recovery_library")
    ui = core._load_ui(APP).TerminalUI()
    if not ui.confirm("Restore the prior verified Git revision, or finish the first setup if no prior revision exists?"):
        return
    with core.operation_lock(os.path.dirname(APP)), store.lock():
        direct.safety_gate(core, recovery, APP)
        store.resume(library)
    print("The direct Git transaction has been reconciled.")


def main(args):
    if args == ["--recover-direct"]:
        return recover()
    if os.path.lexists(os.path.join(STATE, "transaction.json")):
        raise ValueError("A direct Git transaction is pending. Run the installed launcher with --recover-direct.")
    # Before the one-time migration, keep the installed, guarded v96 menu usable.
    if not os.path.lexists(os.path.join(STATE, RECEIPT)):
        if args[:1] == ["--service"]:
            path = os.path.join(APP, "scripts", "stock-first-feature-service.py")
            args = args[1:]
        else:
            path = os.path.join(APP, "bin", "stock-first-bootstrap.py")
            if not args:
                args = ["--menu"]
        os.execv(sys.executable, [sys.executable, "-B", path] + args)
    sys.modules["stock_first_direct_loader"] = sys.modules[__name__]
    if args[:1] == ["--verify-stock"]:
        target = "scripts/integrity/stock-integrity-check.py"
        args = args[1:]
    else:
        target = "scripts/stock-first-feature-service.py" if args[:1] == ["--service"] else "bin/stock-first-bootstrap.py"
    if args[:1] == ["--service"] and target == "scripts/stock-first-feature-service.py":
        args = args[1:]
    elif not args and target == "bin/stock-first-bootstrap.py":
        args = ["--menu"]
    path = core_path(target)
    if not path:
        raise ValueError("The selected Git entry point is missing.")
    selected = read_selected(path)
    module = types.ModuleType("__main__")
    module.__file__ = os.path.join(APP, *target.split("/"))
    sys.modules["__main__"] = module
    sys.argv = [module.__file__] + args
    exec(compile(selected[1], module.__file__, "exec", dont_inherit=True), module.__dict__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        print("Direct Git launch stopped: " + str(error), file=sys.stderr)
        print("Use the independently retained Stock First recovery entry point.", file=sys.stderr)
        sys.exit(1)

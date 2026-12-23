#!/usr/bin/env python3
"""Read-only Stock First development menu."""

import sys

sys.dont_write_bytecode = True
import time

MENU_IMPORT_STARTED = time.perf_counter()
import importlib.util
import json
import os
import re
import stat

_NO_STATE_CHANGE = object()
_LOG_PATTERNS_READY = False
_SITE_INITIALIZED = False

_ADDON_RELEASES = {
    "fluidd": ("Fluidd", "fluidd-core/fluidd"),
    "mainsail": ("Mainsail", "mainsail-crew/mainsail"),
    "camera": ("go2rtc", "AlexxIT/go2rtc"),
}


def _stable_release_version(value):
    """Accept only unambiguous three-part stable versions."""
    import re
    if not isinstance(value, str) or len(value) > 32:
        return None
    match = re.fullmatch(r"v?(0|[1-9][0-9]{0,7})\.(0|[1-9][0-9]{0,7})\.(0|[1-9][0-9]{0,7})", value)
    return tuple(int(part) for part in match.groups()) if match else None


def _fetch_addon_release(repository):
    """Read public release metadata from a fixed upstream without credentials."""
    import json
    import urllib.request

    if repository not in {repo for _, repo in _ADDON_RELEASES.values()}:
        raise ValueError("Unknown upstream repository.")

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(
        "https://api.github.com/repos/" + repository + "/releases/latest",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "Sw3Defy-Helper-Script"},
    )
    with opener.open(request, timeout=3) as response:
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("Release metadata is too large.")
    release = json.loads(data)
    if (not isinstance(release, dict) or release.get("draft") is not False or
            release.get("prerelease") is not False or
            _stable_release_version(release.get("tag_name")) is None):
        raise ValueError("Stable release identity is unavailable.")
    return release["tag_name"]


def _addon_update_results(registry, fetch=_fetch_addon_release):
    """Compare recorded installed versions with public stable release tags."""
    import http.client

    results = []
    features = registry.get("features", {})
    if "timelapse" in features:
        version = features["timelapse"].get("version")
        results.append(("Moonraker Timelapse",
                        "Managed by the Helper Script core" if version == "1.0.0"
                        else "Installed version unknown"))
    for feature, (label, repository) in _ADDON_RELEASES.items():
        if feature not in features:
            continue
        entry = features[feature]
        installed = entry.get("version") if isinstance(entry, dict) else None
        current = _stable_release_version(installed)
        if current is None:
            results.append((label, "Installed version unknown"))
            continue
        try:
            tag = fetch(repository)
            latest = _stable_release_version(tag)
            if latest is None:
                raise ValueError("Unrecognized release version.")
        except (ImportError, OSError, ValueError, TypeError, http.client.HTTPException):
            results.append((label, "Release information unavailable"))
            continue
        status = ("Update available" if latest > current else
                  "Current" if latest == current else "Installed version is newer")
        results.append((label, "{} (installed {}, latest {})".format(status, installed, tag)))
    return results


def _check_addon_updates(ui, registry):
    if not ui.confirm("Check public GitHub release information for installed add-ons? "
                      "This sends unauthenticated requests to their official repositories. "
                      "No files will be installed or changed."):
        ui.status("INFO", "Update check cancelled.")
        return
    results = _addon_update_results(registry)
    if not results:
        ui.status("INFO", "No supported add-ons are recorded as installed.")
    for label, result in results:
        ui.status("INFO", label + ": " + result)


def _prepare_log_patterns():
    global _LOG_PATTERNS_READY, _LOG_SECRET_VALUE, _LOG_AUTH_HEADER, _LOG_COOKIE_HEADER
    global _LOG_TOKEN_QUERY, _LOG_PRIVATE_IPV4, _LOG_MAC
    if _LOG_PATTERNS_READY:
        return
    import re
    _LOG_SECRET_VALUE = re.compile(
        r"(?i)([\"']?\b(?:password|passwd|secret|credential|api[ _-]?key|"
        r"[\w-]*token|authorization|cookie|set-cookie|session(?:[_-]?id)?|"
        r"sid|jwt|csrf|serial(?:[_ -]?number)?|uuid|ssid|wpa[_-]?passphrase)"
        r"\b[\"']?\s*[:=]\s*)"
        r"(?:\[[^\]]*\]|\"[^\"]*\"|'[^']*'|[^\s,;}\]]+)"
    )
    _LOG_AUTH_HEADER = re.compile(
        r"(?i)(\bAuthorization\s*[:=]\s*)"
        r"(?:\"[^\"]*\"|'[^']*'|[A-Za-z][A-Za-z0-9_-]*\s+[^\s,;}]+|[^\s,;}]+)"
    )
    _LOG_COOKIE_HEADER = re.compile(
        r"(?i)(\b(?:set-cookie|cookie)\s*[:=]\s*).+"
    )
    _LOG_TOKEN_QUERY = re.compile(
        r"(?i)([?&](?:[\w-]*token|api[_-]?key|jwt)=)[^&\s]+"
    )
    _LOG_PRIVATE_IPV4 = re.compile(
        r"(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|"
        r"172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2}|169\.254(?:\.\d{1,3}){2}|"
        r"127(?:\.\d{1,3}){3})"
        r"(?![\d.])"
    )
    _LOG_MAC = re.compile(r"(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b")
    _LOG_PATTERNS_READY = True


def _redact_log_line(line):
    """Hide common credentials and private network identifiers in displayed logs."""
    _prepare_log_patterns()
    line = _LOG_COOKIE_HEADER.sub(r"\1[redacted]", line)
    line = _LOG_AUTH_HEADER.sub(r"\1[redacted]", line)
    line = _LOG_SECRET_VALUE.sub(r"\1[redacted]", line)
    line = _LOG_TOKEN_QUERY.sub(r"\1[redacted]", line)
    line = _LOG_PRIVATE_IPV4.sub("[private-ip]", line)
    return _LOG_MAC.sub("[mac]", line)[:1000]


def _load_direct(path, name):
    """Load selected bytes once, keeping the logical installed module path."""
    direct = sys.modules.get("stock_first_direct_loader")
    if not direct:
        return None
    logical = os.path.abspath(path)
    source = logical
    if logical.startswith(direct.APP + os.sep):
        target = os.path.relpath(logical, direct.APP).replace(os.sep, "/")
        component = "core"
        if target.startswith("features/module-"):
            import re
            match = re.fullmatch(r"features/module-([a-z][a-z-]*)/files/(.+)", target)
            if match:
                component, target = match.groups()
        record = direct.selection()["components"].get(component)
        entry = record and record["files"].get(target)
        if not entry:
            return None
        source = os.path.join(direct.STATE, component, *entry["path"].split("/"))
    selected = direct.read_selected(source)
    if selected is None:
        return None
    import types
    module = types.ModuleType(name)
    module.__file__ = logical if logical.startswith(direct.APP + os.sep) else selected[0]
    exec(compile(selected[1], module.__file__, "exec", dont_inherit=True), module.__dict__)
    return module


def load(path, name):
    module = _load_direct(path, name)
    if module is not None:
        return module
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_installed(path, name):
    module = _load_direct(path, name)
    if module is not None:
        return module
    if os.path.realpath(path) != os.path.abspath(path):
        raise RuntimeError("Installed module path contains a symbolic link")
    parent = os.path.dirname(os.path.abspath(path))
    for directory in (os.path.dirname(parent), parent):
        info = os.lstat(directory)
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                stat.S_IMODE(info.st_mode) != 0o700):
            raise RuntimeError("Installed module directory permissions are unsafe")
    info = os.lstat(path)
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
            info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o700):
        raise RuntimeError("Installed module permissions are unsafe")
    return load(path, name)


def _load_operation_engine(app_root, bootstrap_module=None):
    # The presentation launcher skips site initialization. Restore the normal
    # interpreter environment before dispatching any operation.
    global _SITE_INITIALIZED
    if sys.flags.no_site and not _SITE_INITIALIZED:
        import site
        site.main()
        _SITE_INITIALIZED = True
    return bootstrap_module or load_installed(
        os.path.join(app_root, "bin", "stock-first-bootstrap.py"), "stock_first_bootstrap")


def _presentation_registry(app_root):
    """Read only secure menu metadata. Operations revalidate with the engine."""
    if os.path.realpath(app_root) != os.path.abspath(app_root):
        raise RuntimeError("The installation path contains a symbolic link")
    root = os.lstat(app_root)
    if (not stat.S_ISDIR(root.st_mode) or root.st_uid != 0 or root.st_gid != 0 or
            stat.S_IMODE(root.st_mode) != 0o700):
        raise RuntimeError("The installation directory is insecure")
    for journal in (".stock-first-core-update-transaction.json", ".stock-first-feature-transaction.json"):
        if os.path.lexists(os.path.join(os.path.dirname(app_root), journal)):
            raise RuntimeError("An interrupted transaction requires recovery")
    path = os.path.join(app_root, "ownership-registry.json")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0 or
                info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600 or
                info.st_size > 16 * 1024 * 1024):
            raise RuntimeError("The ownership metadata is insecure")
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise RuntimeError("Duplicate ownership metadata")
                result[key] = value
            return result
        with os.fdopen(fd, "r", encoding="utf-8", closefd=False) as stream:
            registry = json.load(stream, object_pairs_hook=unique)
        after = os.fstat(fd)
        if (info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns) != (
                after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise RuntimeError("Ownership metadata changed during reading")
    finally:
        os.close(fd)
    if (not isinstance(registry, dict) or registry.get("schema") != 1 or
            registry.get("transaction_state") != "committed" or
            not isinstance(registry.get("features"), dict)):
        raise RuntimeError("Installation metadata is invalid")
    return registry


def _presentation_statuses(ui_module, registry, recovery_path, failed=False):
    statuses = ui_module.safe_status_from_registry(registry)
    for number, name in ((3, "fluidd"), (4, "mainsail"), (5, "camera"),
                         (12, "timelapse-standalone"), (14, "entware"),
                         (15, "octoeverywhere"), (16, "mobileraker"),
                         (17, "github-backup")):
        feature = registry.get("features", {}).get(name)
        statuses[number] = ("NOT INSTALLED" if feature is None else
                            "DISABLED" if isinstance(feature, dict) and
                            feature.get("transaction_state") == "disabled" else
                            "INSTALLED" if isinstance(feature, dict) and
                            feature.get("transaction_state") == "active"
                            else "UNKNOWN")
    if failed:
        statuses = {number: "LOCKED" for number in ui_module.FEATURES}
    statuses[31] = statuses[32] = "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED"
    return statuses


def _show_feature_header(ui, ui_module, choice, registry, statuses):
    keys = {3: "fluidd", 4: "mainsail", 5: "camera", 12: "timelapse-standalone",
            14: "entware", 15: "octoeverywhere", 16: "mobileraker", 17: "github-backup"}
    feature = registry.get("features", {}).get(keys.get(choice), {})
    if not isinstance(feature, dict):
        feature = {}
    host = os.environ.get("SSH_CONNECTION", "").split()
    access = None
    if choice in (3, 4) and feature and len(host) == 4:
        address = "[" + host[2] + "]" if ":" in host[2] else host[2]
        access = "http://{}:{}".format(address, 4408 if choice == 3 else 4409)
    ui.feature_header(choice, statuses.get(choice, "UNKNOWN"), feature.get("version"), access)


_SIMPLE_SUBMENUS = {
    1: "Inspect stock references and recovery history", 2: "Inspect or restore native Moonraker",
    13: "Review desktop setup",
    19: "Create a private configuration backup", 20: "Prepare a selective restore review",
    24: "View recent Klipper log", 25: "View recent Moonraker log", 26: "Show installed features",
    28: "Audit Moonraker configuration", 29: "Inspect firmware information",
    31: "Disable all add-ons and verify stock operation", 32: "Uninstall Helper Script components",
}


def _choose_simple_action(ui, choice):
    if choice not in _SIMPLE_SUBMENUS:
        return True
    ui.submenu((_SIMPLE_SUBMENUS[choice],))
    while True:
        ui.prompt()
        try:
            answer = ui._read()
        except (EOFError, KeyboardInterrupt):
            return False
        if answer == "1":
            return True
        if answer in (None, "", "0"):
            return False
        ui.status("WARN", "Choose a listed option or 0 to return.")


def run_fast(app_root, *, bootstrap_module=None, startup_started=None):
    """Keep refreshes nonblocking after returning from an operation."""
    while True:
        result = _run_fast_once(app_root, bootstrap_module=bootstrap_module,
                                startup_started=startup_started)
        if result != -1:
            return result
        startup_started = time.perf_counter()


def _run_fast_once(app_root, *, bootstrap_module=None, startup_started=None):
    """Render without importing the transaction engine or validating history."""
    started = MENU_IMPORT_STARTED if startup_started is None else startup_started
    ui_module = load_installed(os.path.join(app_root, "scripts", "stock-first-ui.py"),
                               "stock_first_ui")
    ui = ui_module.TerminalUI()
    # The direct launcher execs the selected revision. Carry the existing
    # operation timer across that exec so it ends at the first usable prompt.
    resume = os.environ.pop("STOCK_FIRST_OPERATION_STARTED", "")
    try:
        operation_started = float(resume)
        if 0 <= operation_started <= time.perf_counter():
            ui.pending_operation_timing = (operation_started, 0.0, "Manage component releases")
    except ValueError:
        pass
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    import threading
    registry = {}
    metadata_ready = threading.Event()
    metadata_error = []
    info = {"version": "PENDING", "stock_integrity": "NOT AUDITED",
            "stock_integrity_source": "NOT_RUN_THIS_SESSION",
            "state": "PENDING", "cfs": {"status": "PENDING"}}
    ui.startup_started = started
    observations = {}
    observation_done = threading.Event()
    observation_lock = threading.Lock()
    observations_shown = False
    observation_started = False
    refresh_requested = False

    def collect_observations():
        # Display only. These results never authorize an operation or replace
        # its live safety checks. Do not delay the first interactive prompt.
        result = {}
        try:
            loaded = _presentation_registry(app_root)
            core = loaded.get("features", {}).get("stock-first-core", {})
            version = core.get("version", "UNKNOWN") if isinstance(core, dict) else "UNKNOWN"
            if not isinstance(version, str) or len(version) > 40 or not version.isprintable():
                version = "UNKNOWN"
            registry.update(loaded)
            result["version"] = version
        except Exception as error:
            metadata_error.append(str(error))
            result["version"] = "UNKNOWN"
        finally:
            metadata_ready.set()
        if metadata_error:
            return result
        try:
            engine = bootstrap_module or load_installed(
                os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
                "stock_first_menu_observations")
            connection = os.environ.get("SSH_CONNECTION", "").split()
            try:
                address = engine.detect_ip_address()
                result["ip"] = (address if address != "UNKNOWN" else
                                connection[2] if len(connection) == 4 else "UNKNOWN")
            except (OSError, ValueError, RuntimeError):
                result["ip"] = connection[2] if len(connection) == 4 else "UNKNOWN"
            try:
                runtime = engine.detect_menu_runtime(timeout=0.8)
                result.update(state=runtime.get("state", "UNKNOWN"),
                    cfs=runtime.get("cfs", {}), runtime_metadata_source=(
                        "LAST_OBSERVED_MOONRAKER" if runtime.get("source") == "LIVE_MOONRAKER"
                        else runtime.get("source", "UNAVAILABLE")))
            except Exception:
                result.update(state="UNKNOWN", cfs={"status": "UNKNOWN"})
            try:
                try:
                    approved = engine.load_approved_identity(app_root)
                except (OSError, ValueError, RuntimeError):
                    approved = None
                observed = engine.detect_device_identity(approved)
                for key in ("model", "model_code", "firmware", "architecture", "platform",
                            "os", "openwrt_version"):
                    result[key] = observed.get(key, "UNKNOWN")
                result["model_source"] = ("APPROVED_REFERENCE" if approved and
                    observed.get("model_code", "UNKNOWN") != "UNKNOWN" else "UNKNOWN")
                result["firmware_warning"] = observed.get("firmware_warning")
                result["firmware_validation"] = observed.get(
                    "firmware_build_validation", "UNKNOWN")
                if approved and observed:
                    result["firmware_validation_source"] = "APPROVED_REFERENCE"
            except (OSError, ValueError, RuntimeError):
                result["firmware_validation"] = "UNKNOWN"
            result["latest_integrity_record"] = _latest_integrity_record(
                app_root, registry, engine)
        except Exception:
            result.setdefault("state", "UNKNOWN")
            result.setdefault("cfs", {"status": "UNKNOWN"})
        return result

    def observe():
        nonlocal observation_started, refresh_requested
        while True:
            metadata_error.clear()
            result = collect_observations()
            with observation_lock:
                # An explicit refresh during a read requires a new observation.
                # Publish only the latest complete result and never overlap reads.
                if refresh_requested:
                    refresh_requested = False
                    continue
                observations.clear()
                observations.update(result)
                observation_started = False
                observation_done.set()
                return

    def start_observations(refresh=False):
        nonlocal observation_started, refresh_requested
        with observation_lock:
            if refresh:
                observation_done.clear()
                observations.clear()
                if observation_started:
                    refresh_requested = True
                    return
                metadata_error.clear()
            elif observation_started or observation_done.is_set():
                return
            observation_started = True
        try:
            threading.Thread(target=observe, daemon=True).start()
        except RuntimeError:
            with observation_lock:
                observation_started = False
                metadata_error.append("Background metadata loading is unavailable.")
                observations["version"] = "UNKNOWN"
                metadata_ready.set()
                observation_done.set()

    selected = None
    while True:
        observations_shown = observation_done.is_set()
        info.update(observations)
        if not metadata_ready.is_set():
            statuses = {number: "UNKNOWN" for number in ui_module.FEATURES}
        else:
            statuses = _presentation_statuses(ui_module, registry, recovery_path,
                                              failed=not bool(registry))
        def refresh_display():
            nonlocal observations_shown
            if observations_shown or not observation_done.is_set():
                return None
            observations_shown = True
            info.update(observations)
            return dict(info), _presentation_statuses(
                ui_module, registry, recovery_path, failed=not bool(registry))

        ui.menu_refresh = refresh_display
        choice = ui.menu(info, statuses,
                         on_prompt=start_observations)
        ui.startup_started = None
        if choice == 0:
            ui.line("Goodbye.", ui_module.CYAN)
            return 0
        # A selection needs the strict metadata result. The subsequent
        # operation still performs its own live ownership and safety gates.
        if not observation_started:
            start_observations()
        metadata_ready.wait()
        if metadata_error:
            ui.status("WARN", "Installation metadata unavailable: " + metadata_error[0])
        else:
            statuses = _presentation_statuses(ui_module, registry, recovery_path)
        if choice == -1:
            start_observations(refresh=True)
            info.clear()
            core = registry.get("features", {}).get("stock-first-core", {})
            info.update(version=core.get("version", "PENDING") if isinstance(core, dict) else "PENDING",
                stock_integrity="NOT AUDITED",
                stock_integrity_source="NOT_RUN_THIS_SESSION", state="PENDING",
                cfs={"status": "PENDING"})
            ui.return_to_menu_started = time.perf_counter()
            continue
        if not registry and choice not in (31, 32):
            ui.return_to_menu_started = time.perf_counter()
            continue
        if choice in ui_module.FEATURES:
            _show_feature_header(ui, ui_module, choice, registry, statuses)
            if not _choose_simple_action(ui, choice):
                ui.return_to_menu_started = time.perf_counter()
                continue
        if choice == 26 and registry:
            _show_features(ui, registry)
            ui.return_to_menu_started = time.perf_counter()
            continue
        if choice == 27:
            break
        if choice in range(7, 24) and choice not in (11, 12, 13, 14, 15, 16, 17, 19, 20):
            ui.status("WARN", ui_module.FEATURES[choice] + " is locked pending individual validation.")
            ui.return_to_menu_started = time.perf_counter()
            continue
        feature_id = {3: "fluidd", 4: "mainsail", 5: "camera", 12: "timelapse-standalone",
                      15: "octoeverywhere", 16: "mobileraker"}.get(choice)
        feature = registry.get("features", {}).get(feature_id, {}) if feature_id else {}
        state = feature.get("transaction_state") if isinstance(feature, dict) else None
        if state not in ("active", "disabled"):
            break
        action = _choose_frontend_action(ui, feature_id, state)
        if action in (None, "cancel"):
            ui.return_to_menu_started = time.perf_counter()
            continue
        selected = (state, action)
        break
    bootstrap = _load_operation_engine(app_root, bootstrap_module=bootstrap_module)
    return run(app_root, bootstrap_module=bootstrap, startup_started=started,
               first_choice=choice, first_action=selected, display_result=observations,
               display_event=observation_done)


def run(app_root, already_verified=False, bootstrap_module=None,
        startup_started=None, bootstrap_import_elapsed=None,
        bootstrap_dispatch_elapsed=None, menu_import_elapsed=None, first_choice=None,
        first_action=None, display_result=None, display_event=None):
    import threading
    run_started = time.perf_counter()
    if startup_started is None:
        startup_started = MENU_IMPORT_STARTED
    if menu_import_elapsed is None:
        menu_import_elapsed = run_started - MENU_IMPORT_STARTED
    phase_started = run_started
    ui_module = load(os.path.join(app_root, "scripts", "stock-first-ui.py"),
                     "stock_first_ui")
    bootstrap = bootstrap_module if bootstrap_module is not None else load(
        os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
        "stock_first_bootstrap")
    module_load_elapsed = time.perf_counter() - phase_started
    ui = ui_module.TerminalUI()
    startup_error = None
    registry = {}
    phase_started = time.perf_counter()
    # Presentation only: do not hash installed payloads or audit live stock.
    try:
        bootstrap.secure_directory(app_root, exact_mode=0o700)
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if (registry.get("schema") != 1 or
                registry.get("transaction_state") != "committed" or
                not isinstance(registry.get("features"), dict)):
            raise RuntimeError("Installation metadata is invalid")
        for journal in (bootstrap.CORE_UPDATE_JOURNAL, bootstrap.FEATURE_UPDATE_JOURNAL):
            if os.path.lexists(os.path.join(os.path.dirname(app_root), journal)):
                raise RuntimeError("An interrupted transaction requires recovery")
    except Exception as error:
        startup_error = str(error)
        registry = {}
        ui.status("WARN", "Installation metadata unavailable; ordinary actions blocked.")
    registry_elapsed = time.perf_counter() - phase_started
    if first_choice is None:
        info = {"version": bootstrap.APP_VERSION, "stock_integrity": "NOT AUDITED"}
        # Overlap the single bounded native read with local identity/history work.
        # This result is for display only and never authorizes an operation.
        runtime_result = {}

        def read_runtime():
            started = time.perf_counter()
            try:
                runtime_result["value"] = bootstrap.detect_menu_runtime(timeout=0.8)
            except Exception:
                runtime_result["value"] = {"state": "UNKNOWN", "cfs": {"status": "UNKNOWN",
                    "units": "UNKNOWN", "filament_slots": "UNKNOWN", "api": "UNAVAILABLE"},
                    "source": "UNAVAILABLE"}
            runtime_result["elapsed"] = time.perf_counter() - started

        runtime_thread = threading.Thread(target=read_runtime, daemon=True)
        try:
            runtime_thread.start()
        except RuntimeError:
            runtime_thread = None
            read_runtime()
        # Firmware identity includes a bounded native subprocess. Overlap it with
        # the independent history read while retaining both verified results.
        identity_result = {}

        def read_identity():
            started = time.perf_counter()
            try:
                approved = bootstrap.load_approved_identity(app_root)
                identity_result["value"] = bootstrap.detect_device_identity(approved)
            except (OSError, RuntimeError, ValueError):
                identity_result["value"] = {}
            finally:
                identity_result["elapsed"] = time.perf_counter() - started

        identity_thread = threading.Thread(target=read_identity, daemon=True)
        try:
            identity_thread.start()
        except RuntimeError:
            identity_thread = None
            read_identity()
        # A recorded check is displayed separately and explicitly as historical;
        # it never changes the current comprehensive-audit status or operation guards.
        info["stock_integrity_source"] = "NOT_RUN_THIS_SESSION"
        phase_started = time.perf_counter()
        info["latest_integrity_record"] = _latest_integrity_record(
            app_root, registry, bootstrap)
        integrity_history_elapsed = time.perf_counter() - phase_started
        if identity_thread is not None:
            identity_thread.join()
        observed = identity_result.get("value", {})
        for key in ("model", "model_code", "firmware", "architecture",
                    "platform", "os", "openwrt_version", "firmware_warning"):
            info[key] = observed.get(key, "UNKNOWN")
        info["firmware_validation"] = observed.get("firmware_build_validation", "UNKNOWN")
        if observed:
            info["firmware_validation_source"] = "APPROVED_REFERENCE"
        identity_elapsed = identity_result["elapsed"]
        if runtime_thread is not None:
            runtime_thread.join()
        runtime = runtime_result["value"]
        info["state"] = runtime.get("state", "UNKNOWN")
        info["cfs"] = runtime.get("cfs", {"status": "UNKNOWN",
                         "units": "UNKNOWN", "filament_slots": "UNKNOWN",
                         "api": "UNAVAILABLE"})
        info["runtime_metadata_source"] = runtime.get("source", "UNAVAILABLE")
        runtime_elapsed = runtime_result["elapsed"]
    else:
        info = {"version": bootstrap.APP_VERSION, "stock_integrity": "NOT AUDITED",
                "state": "PENDING", "cfs": {"status": "PENDING"}}
        identity_elapsed = runtime_elapsed = integrity_history_elapsed = 0.0
    # Avoid adding an IP discovery subprocess to routine menu startup.
    info["ip"] = os.environ.get("SSH_CONNECTION", "").split()[2] if len(
        os.environ.get("SSH_CONNECTION", "").split()) == 4 else "UNKNOWN"
    statuses = _presentation_statuses(ui_module, registry, os.path.join(
        app_root, "scripts", "stock-first-recovery.py"), failed=startup_error is not None)
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    logs = "/mnt/UDISK/printer_data/logs"
    if first_choice is None:
        ui.progress("[TIME] Menu module loading: {:.3f}s".format(module_load_elapsed))
        if bootstrap_import_elapsed is not None:
            ui.progress("[TIME] Bootstrap initialization to menu dispatch: {:.3f}s".format(
                max(0.0, bootstrap_import_elapsed)))
        if bootstrap_dispatch_elapsed is not None:
            ui.progress("[TIME] Bootstrap menu preparation: {:.3f}s".format(
                max(0.0, bootstrap_dispatch_elapsed)))
        ui.progress("[TIME] Menu script import: {:.3f}s".format(
            max(0.0, menu_import_elapsed)))
        ui.progress("[TIME] Registry metadata: {:.3f}s".format(registry_elapsed))
        ui.progress("[TIME] Firmware/build identity: {:.3f}s".format(identity_elapsed))
        ui.progress("[TIME] Live printer/CFS metadata: {:.3f}s".format(runtime_elapsed))
        ui.progress("[TIME] Validated integrity history metadata: {:.3f}s".format(
            integrity_history_elapsed))
        ui.progress("[TIME] Menu startup to first render: {:.3f}s".format(
            time.perf_counter() - startup_started))
        ui.startup_started = startup_started
    else:
        ui.startup_started = None
    pending_choice = first_choice
    pending_action = first_action
    live_result = {} if display_result is None else display_result
    display_shown = False
    if display_event is None:
        display_event = threading.Event()
        if display_result is not None or first_choice is None:
            display_event.set()
    if first_choice is not None and display_result is None:
        def collect_display_status():
            try:
                runtime = bootstrap.detect_menu_runtime(timeout=0.8)
                live_result.update(state=runtime.get("state", "UNKNOWN"),
                    cfs=runtime.get("cfs", {}), runtime_metadata_source=runtime.get("source", "UNAVAILABLE"))
                observed = bootstrap.detect_device_identity(bootstrap.load_approved_identity(app_root))
                for key in ("model", "model_code", "firmware", "architecture", "platform",
                            "os", "openwrt_version", "firmware_warning"):
                    live_result[key] = observed.get(key, "UNKNOWN")
                live_result["firmware_validation"] = observed.get("firmware_build_validation", "UNKNOWN")
                if observed:
                    live_result["firmware_validation_source"] = "APPROVED_REFERENCE"
                live_result["latest_integrity_record"] = _latest_integrity_record(app_root, registry, bootstrap)
            except Exception:
                live_result.setdefault("state", "UNKNOWN")
            finally:
                display_event.set()
        threading.Thread(target=collect_display_status, daemon=True).start()
    while True:
        if pending_choice is not None:
            choice, pending_choice = pending_choice, None
        else:
            info.update(live_result)
            def refresh_display():
                nonlocal display_shown
                if display_shown or not display_event.is_set():
                    return None
                display_shown = True
                info.update(live_result)
                return dict(info), dict(statuses)
            ui.menu_refresh = refresh_display
            choice = ui.menu(info, statuses)
            if choice in ui_module.FEATURES:
                _show_feature_header(ui, ui_module, choice, registry, statuses)
                if not _choose_simple_action(ui, choice):
                    ui.return_to_menu_started = time.perf_counter()
                    continue
        selected, pending_action = pending_action, None
        if choice == -1:
            return -1
        if choice == 0:
            ui.line("Goodbye.", ui_module.CYAN)
            return 0
        if choice in (31, 32):
            def recovery_action():
                manager = None
                try:
                    recovery = load(recovery_path, "stock_first_recovery")
                    if choice == 31:
                        manager = _stock_mode_manager(recovery, app_root, ui, bootstrap)
                        ui.perform("Disable All Add-ons - Stock Mode", _run_stock_mode,
                                   manager, recovery, ui)
                    else:
                        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
                        ui.perform("Complete Uninstall", _uninstall_direct, manager, app_root, bootstrap)
                except Exception as error:
                    try:
                        if manager is not None:
                            manager._record_library_event("operation_failure", {
                                "operation": "revert-to-stock" if choice == 31
                                else "complete-uninstall"})
                    except Exception:
                        pass
                    ui.status("FAIL", "Recovery could not be verified; no success was reported.")
                    ui.status("WARN", str(error))
            label = ("Disable All Add-ons (Stock Mode)" if choice == 31 else
                     "Uninstall Helper Script and Restore Stock")
            _timed_operation(ui, label, recovery_action)
            if not os.path.isdir(app_root):
                report_timing = getattr(ui, "report_timed_operation_without_menu", None)
                if callable(report_timing):
                    report_timing()
                return 0
            continue
        if startup_error is not None:
            ui.status("FAIL", "Verify stock integrity before using other menu actions.")
            continue
        if choice == 1:
            _timed_operation(ui, "Stock reference action",
                             lambda: _reference_library(ui, app_root))
        elif choice == 2:
            _timed_operation(ui, "Stock Moonraker assessment",
                             lambda: _stock_moonraker(ui, app_root, bootstrap))
        elif choice == 3:
            registry, statuses = _timed_operation(
                ui, "Fluidd operation", lambda: _frontend_menu_action(
                    choice, ui, app_root, bootstrap, ui_module,
                    registry, statuses, selected=selected))
        elif choice == 4:
            registry, statuses = _timed_operation(
                ui, "Mainsail operation", lambda: _frontend_menu_action(
                    choice, ui, app_root, bootstrap, ui_module,
                    registry, statuses, selected=selected))
        elif choice == 5:
            registry, statuses = _run_camera_operation(
                ui, choice, app_root, bootstrap, ui_module, registry, statuses,
                selected=selected)
        elif choice == 11:
            _timed_operation(ui, "Input calibration", lambda: _calibration_menu_action(
                ui, app_root, bootstrap))
        elif choice == 33:
            _timed_operation(ui, "Advanced Klipper Macros", lambda: _advanced_macros_action(
                ui, app_root, bootstrap))
        elif choice == 12:
            _timed_operation(ui, "Timelapse operation", lambda: _timelapse_action(
                ui, app_root, bootstrap, selected=selected))
        elif choice == 13:
            _timed_operation(ui, "HelixScreen preparation", lambda: _helixscreen_plan(ui))
        elif choice == 14:
            _timed_operation(ui, "Entware operation",
                             lambda: _entware_action(ui, app_root, bootstrap))
        elif choice in (15, 16):
            _timed_operation(ui, "Companion operation", lambda: _companion_action(
                ui, app_root, bootstrap, "octoeverywhere" if choice == 15 else "mobileraker",
                selected=selected))
        elif choice == 17:
            _timed_operation(ui, "GitHub Configuration Backup",
                             lambda: _github_action(ui, app_root, bootstrap))
        elif choice == 19:
            _timed_operation(ui, "Configuration backup",
                             lambda: _config_backup_action(ui, app_root, bootstrap))
        elif choice == 20:
            _timed_operation(ui, "Selective restore review",
                             lambda: _config_restore_review_action(ui, app_root, bootstrap))
        elif choice == 24:
            _timed_operation(ui, "Klipper log viewer",
                             lambda: _tail(ui, os.path.join(logs, "klippy.log"), "Klipper log"))
        elif choice == 25:
            _timed_operation(ui, "Moonraker log viewer",
                             lambda: _tail(ui, os.path.join(logs, "moonraker.log"), "Moonraker log"))
        elif choice == 26:
            _timed_operation(ui, "Installed feature display",
                             lambda: _show_features(ui, registry))
        elif choice == 27:
            _timed_operation(ui, "Manage component releases",
                             lambda: _modular_action(ui, app_root, bootstrap, registry))
            try:
                registry = _presentation_registry(app_root)
                statuses = _presentation_statuses(ui_module, registry, recovery_path)
            except (OSError, ValueError, RuntimeError):
                startup_error = "Installation metadata unavailable"
        elif choice == 28:
            _timed_operation(ui, "Moonraker topology audit",
                             lambda: _moonraker_audit(ui, app_root))
        elif choice == 29:
            _timed_operation(ui, "Firmware inspector",
                             lambda: _firmware_summary(ui, app_root, bootstrap))
        else:
            name = ui_module.FEATURES[choice]
            ui.status("WARN", name + " is locked pending individual validation.")


def _verified_core_component(app_root, bootstrap, registry, relative, module=None):
    if module is not None:
        path = _feature_component_path(app_root, bootstrap, registry, module, relative)
        return load_installed(path, "stock_first_" + module.replace("-", "_"))
    direct = sys.modules.get("stock_first_direct_loader")
    if (direct and app_root == direct.APP and
            relative in direct.selection()["components"]["core"]["files"]):
        return load_installed(os.path.join(app_root, *relative.split("/")),
                              "stock_first_" + relative.replace("/", "_").replace("-", "_"))
    core = registry.get("features", {}).get(bootstrap.CORE_FEATURE_ID, {})
    entries = [item for item in core.get("owned_paths", [])
               if item.get("path") == relative]
    path = os.path.join(app_root, *relative.split("/"))
    bootstrap.reject_symlink_components(path)
    if len(entries) != 1 or bootstrap._registry_entry(app_root, relative) != entries[0]:
        raise RuntimeError("The required Helper Script component differs from ownership.")
    return load_installed(path, "stock_first_" + relative.replace("/", "_").replace("-", "_"))


def _modular_library(app_root, bootstrap, registry):
    return _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-modular.py")


def _feature_component_path(app_root, bootstrap, registry, module, relative):
    library = _modular_library(app_root, bootstrap, registry)
    path = library.resolve(app_root, bootstrap, registry, module, relative)
    if path is not None:
        return path
    direct = sys.modules.get("stock_first_direct_loader")
    if direct and app_root == direct.APP:
        path = direct.core_path(relative)
        if path:
            return path
    entries = [item for item in registry["features"][bootstrap.CORE_FEATURE_ID]["owned_paths"]
               if item["path"] == relative]
    path = os.path.join(app_root, *relative.split("/"))
    bootstrap.reject_symlink_components(path)
    if len(entries) != 1 or bootstrap._registry_entry(app_root, relative) != entries[0]:
        raise RuntimeError("The retained feature component differs from ownership.")
    return path


def _install_pinned_frontend(ui, app_root, bootstrap, registry, service, feature, lifecycle, **kwargs):
    profile = service.FEATURE_PROFILES[feature]
    library = _modular_library(app_root, bootstrap, registry)
    with library.official_payload(app_root, bootstrap, feature, profile["version"],
                                  profile["package_sha256"]) as path:
        return ui.perform('Install and activate managed feature', lifecycle.install_and_activate, path, confirm=lambda _message: True, **kwargs)


def _git_update_runtime(ui, app_root, bootstrap, registry, manager):
    runtime = _verified_core_component(app_root, bootstrap, registry,
                                      "scripts/stock-first-git-runtime.py")
    selected = runtime.installed(bootstrap, app_root, registry)
    if selected:
        return selected, registry
    if not ui.confirm("Install the private pinned Git HTTPS runtime? It is required for "
                      "Git updates and will not change native services."):
        return None, registry
    entware = _verified_core_component(app_root, bootstrap, registry,
                                       "scripts/stock-first-entware.py")
    if not ui.perform("Install private Git runtime", runtime.install, manager, bootstrap, entware):
        return None, registry
    registry = _read_managed_registry(app_root, bootstrap)
    selected = runtime.installed(bootstrap, app_root, registry)
    if not selected:
        raise ValueError("The installed Git runtime could not be verified.")
    return selected, registry


def _initialize_restore_baseline(bootstrap, direct, updates, library, recovery, app_root, runtime):
    """Use the published revision matching the frozen restore fallback for rollback."""
    root = os.path.join(os.path.dirname(app_root), ".stock-first-direct")
    store = direct.DirectStore(bootstrap, updates, root, runtime)
    with bootstrap.operation_lock(os.path.dirname(app_root)), store.lock():
        direct.safety_gate(bootstrap, recovery, app_root)
        receipt = store.receipt()
        if "config-restore" in receipt["components"]:
            return
        registry = _read_managed_registry(app_root, bootstrap)
        if "module-config-restore" in registry["features"]:
            return
        # _initialize_feature verifies every pinned manifest file against the
        # selected core's owned fallback before publishing the initial checkout.
        baseline = dict(receipt["components"]["core"],
                        commit="e55be56f0dc8a3030a21ba8820c9e24d065b0fdc")
        repo, fresh = store._prepare_repo("config-restore")
        if not fresh:
            raise ValueError("An unregistered restore checkout was preserved for review.")
        try:
            store._initialize_feature("config-restore", library, app_root, baseline, repo)
        except BaseException:
            store._discard_new_empty_repo("config-restore", repo)
            raise


def _modular_action(ui, app_root, bootstrap, registry):
    """Select a direct Git release. The legacy publisher is never used here."""
    ui.submenu(("Check published add-on updates", "Manage core and feature Git releases"))
    ui.prompt()
    try:
        choice = ui._read()
    except (EOFError, KeyboardInterrupt):
        return
    if choice == "1":
        return _check_addon_updates(ui, registry)
    if choice != "2":
        return
    return _direct_action(ui, app_root, bootstrap, registry)


def _timed_direct(ui, label, callback):
    """Report one measured phase without changing the operation's timing boundary."""
    started = time.perf_counter()
    try:
        return callback()
    finally:
        ui.progress("[TIME] {}: {:.3f}s".format(label, time.perf_counter() - started))


def _direct_action(ui, app_root, bootstrap, registry):
    try:
        loading = time.perf_counter()
        library = _modular_library(app_root, bootstrap, registry)
        direct = _verified_core_component(app_root, bootstrap, registry,
                                          "scripts/stock-first-direct.py")
        updates = _verified_core_component(app_root, bootstrap, registry,
                                           "scripts/stock-first-git-updates.py")
        recovery = _verified_core_component(app_root, bootstrap, registry,
                                            "scripts/stock-first-recovery.py")
        ui.progress("[TIME] Update modules: {:.3f}s".format(time.perf_counter() - loading))
        loader = sys.modules.get("stock_first_direct_loader")
        if not loader:
            if not ui.confirm("Set up direct Git execution for this installed release? "
                              "The existing installation and independent recovery stay intact."):
                return
            tag = "core-v" + bootstrap.APP_VERSION
            commit = library._api("commits/" + tag, library.fetch).get("sha")
            if not isinstance(commit, str) or not library.COMMIT.fullmatch(commit):
                raise ValueError("The installed release could not be resolved.")
            url = "https://raw.githubusercontent.com/{}/{}/manifests/releases/core.json".format(
                library.REPOSITORY, commit)
            manifest = library.validate_manifest(library.decode(library.fetch(url, library.MAX_MANIFEST)),
                                                 "core", bootstrap)
            release = {"tag": tag, "commit": commit, "manifest": manifest}
            runtime, registry = _git_update_runtime(
                ui, app_root, bootstrap, registry,
                recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap))
            if runtime and ui.perform("Initialize direct Git updates", direct.migrate,
                                      bootstrap, updates, library, recovery, app_root,
                                      registry, runtime, release):
                _restart_direct(app_root, ui)
            return
        root = os.path.join(os.path.dirname(app_root), ".stock-first-direct")
        if os.path.lexists(os.path.join(os.path.dirname(app_root), ".stock-first-direct-cleanup")):
            ui.status("WARN", "Finish the pending Git cleanup before updating.")
            return
        pending = direct.pending_refresh(bootstrap, root)
        if pending:
            ui.line("A feature runtime refresh is pending for " + pending["component"] + ".")
            if ui.confirm("Resume the selected feature's scoped runtime refresh?"):
                _refresh_direct_feature(ui, app_root, bootstrap, direct, pending)
            return
        ui.submenu(("Core release", "Feature releases", "Roll back a revision"))
        ui.prompt()
        choice = ui._read()
        if choice not in ("1", "2", "3"):
            return
        component = "core"
        if choice in ("2", "3"):
            names = sorted(library.MODULES)
            if choice == "3":
                names = ["core"] + names
            for index, name in enumerate(names, 1):
                record = loader.selection()["components"].get(name, {})
                ui.line("{}) {} | {}".format(index, name, record.get("version", "core fallback")))
            ui.line("0) Back")
            ui.prompt()
            try:
                index = int(ui._read() or "0")
            except ValueError:
                return
            if not 1 <= index <= len(names):
                return
            component = names[index - 1]
        if choice == "3":
            release = None
            if not ui.confirm("Select the previous verified {} Git revision?".format(component)):
                return
        else:
            if not ui.confirm("Check the published {} Git release?".format(component)):
                return
            release = _timed_direct(ui, "Release resolution", lambda: library.discover(
                component, bootstrap, allow_development=bootstrap.APP_VERSION.endswith("-dev"),
                git_core=component == "core"))
            current = loader.selection()["components"].get(component, {}).get("version")
            if not current and component != "core":
                current = registry["features"].get("module-" + component, {}).get("version")
            available = (release["manifest"]["version"] if release["manifest"] is not None
                         else release["tag"][len("core-v"):])
            ui.line("{} installed {} | available {}".format(component, current or "core fallback", available))
            if current and (library.version(available) < library.version(current) or
                            (library.version(available) == library.version(current) and
                             component in loader.selection()["components"])):
                return
            if not ui.confirm("Activate only this verified Git revision? An installed affected "
                              "feature may briefly restart its own service."):
                return
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        runtime, _registry = _timed_direct(ui, "Git runtime verification", lambda:
            _git_update_runtime(ui, app_root, bootstrap, registry, manager))
        if not runtime:
            return
        runtime_feature = {"timelapse": "timelapse-standalone"}.get(component, component)
        refresh = (component in ("fluidd", "mainsail", "camera", "timelapse",
                                  "octoeverywhere", "mobileraker", "github-backup") and
                   runtime_feature in registry["features"])
        timings = {}
        started = time.perf_counter()
        def apply_selected():
            try:
                if (component == "config-restore" and choice != "3" and
                        component not in loader.selection()["components"]):
                    _initialize_restore_baseline(bootstrap, direct, updates, library, recovery,
                                                 app_root, runtime)
                result = direct.update(bootstrap, updates, library, recovery, app_root, runtime,
                                       component, release, rollback=choice == "3", refresh=refresh,
                                       was_active=refresh and registry["features"][runtime_feature]["transaction_state"] == "active",
                                       timings=timings, progress=ui)
            finally:
                total = time.perf_counter() - started
                for label, elapsed in timings.items():
                    ui.progress("[TIME] {}: {:.3f}s".format(label, elapsed))
                ui.progress("[TIME] Transaction overhead: {:.3f}s".format(
                    max(0.0, total - sum(timings.values()))))
            if result and refresh:
                pending = direct.pending_refresh(bootstrap, root)
                _refresh_direct_feature(ui, app_root, bootstrap, direct, pending)
            return result
        result = ui.perform(("Roll back " if choice == "3" else "Update ") + component, apply_selected)
        if result:
            ui.status("OK", "The selected Git revision is active.")
            _restart_direct(app_root, ui)
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "Direct Git update stopped.")
        ui.status("WARN", str(error))


def _refresh_direct_feature(ui, app_root, bootstrap, direct, pending):
    """Apply only the selected feature's changed runtime using its owned lifecycle."""
    import hashlib
    loader = sys.modules["stock_first_direct_loader"]
    root = os.path.join(os.path.dirname(app_root), ".stock-first-direct")
    component, commit = pending["component"], pending["commit"]
    with direct.refresh_lock(bootstrap, root):
        loader._selection = None
        record = loader.selection()["components"].get(component, {})
        if record.get("commit") != commit:
            # The Git transaction rolled back before runtime work began.
            direct.finish_refresh(bootstrap, root, component, commit)
            return
        recovery = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                            "scripts/stock-first-recovery.py")
        service = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                           "scripts/stock-first-feature-service.py")
        direct.safety_gate(bootstrap, recovery, app_root)
        registry = _read_managed_registry(app_root, bootstrap)
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        feature_id = "timelapse-standalone" if component == "timelapse" else component
        feature = registry["features"].get(feature_id)
        if not feature:
            raise ValueError("The installed feature disappeared during its pending refresh.")
        if not pending["was_active"] and feature["transaction_state"] == "active":
            raise ValueError("The feature state changed during its pending refresh.")
        entries = {item["path"]: item for item in feature["owned_paths"]}
        def payload(target):
            path = loader.component_path(component, target)
            if not path:
                raise ValueError("The selected feature source is missing.")
            selected = loader.read_selected(path)[1]
            return selected, hashlib.sha256(selected).hexdigest()
        def matches(relative, target):
            return relative in entries and entries[relative]["sha256"] == payload(target)[1]
        if component in ("fluidd", "mainsail"):
            target = "scripts/stock-first-feature-payload/" + component + "-server.py"
            if not matches("features/" + component + "/server.py", target):
                with service.feature_profile(component):
                    if not service.FluiddLifecycle(app_root, manager).update(
                            None, confirm=lambda _message: True):
                        raise ValueError("The selected frontend refresh did not complete.")
        elif component == "camera":
            names = {"server.py": "camera-server.py", "gateway.py": "camera-gateway.py",
                     "viewer.html": "camera-viewer.html", "viewer.css": "camera-viewer.css",
                     "viewer.js": "camera-viewer.js"}
            files = {}
            for name, source in names.items():
                relative = "features/camera/" + name
                data, digest = payload("scripts/stock-first-feature-payload/" + source)
                if relative not in entries:
                    raise ValueError("The installed camera layout differs from its ownership record.")
                if entries[relative]["sha256"] != digest:
                    files[relative] = (data, digest, entries[relative]["mode"])
            if files:
                # The native nginx route, webcam record, binary and user settings
                # remain untouched. Only the registered owned runtime is changed.
                manager._verify_feature_scope("camera")
                relative = "features/camera/manifest.json"
                if relative not in entries:
                    raise ValueError("The camera manifest is not registered.")
                with open(os.path.join(app_root, *relative.split("/")), "rb") as stream:
                    raw = stream.read(1024 * 1024 + 1)
                if len(raw) > 1024 * 1024 or hashlib.sha256(raw).hexdigest() != entries[relative]["sha256"]:
                    raise ValueError("The camera manifest changed.")
                manifest = json.loads(raw)
                for path, (_data, digest, _mode) in files.items():
                    manifest["files"][os.path.basename(path)] = digest
                raw = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
                files[relative] = (raw, hashlib.sha256(raw).hexdigest(), entries[relative]["mode"])
                with service.feature_profile("camera"):
                    active = feature["transaction_state"] == "active"
                    if active and not service.disable_procd(app_root, manager, confirm=lambda _message: True):
                        raise ValueError("The selected camera service could not be stopped.")
                    if not ui.perform("Update owned feature components", manager.transact_feature_components, "camera", files, version=feature["version"],
                                                               confirm=lambda _message: True):
                        raise ValueError("The selected camera runtime update did not complete.")
                    if active and not service.activate_procd(app_root, manager, confirm=lambda _message: True):
                        raise ValueError("The selected camera service could not be restarted.")
        elif component in ("octoeverywhere", "mobileraker"):
            with service.feature_profile(component):
                if not service.CompanionLifecycle(app_root, manager).update(confirm=lambda _message: True):
                    raise ValueError("The selected companion refresh did not complete.")
        elif component in ("timelapse", "github-backup"):
            if component == "timelapse":
                sources = {"server.py": "scripts/stock-first-feature-payload/timelapse-standalone-server.py",
                           "component.py": "scripts/stock-first-feature-payload/timelapse-component.py",
                           "manifest.json": "scripts/stock-first-feature-payload/timelapse-standalone-manifest.json"}
            else:
                sources = {"server.py": "scripts/stock-first-github-backup.py",
                           "lib/git-backup.py": "scripts/stock-first-git-backup.py",
                           "lib/formats.py": "scripts/stock-first-backup-formats.py"}
            files = {}
            for name, source in sources.items():
                relative = "features/" + feature_id + "/" + name
                data, digest = payload(source)
                if relative not in entries:
                    raise ValueError("The installed feature layout differs from its registered runtime.")
                if entries[relative]["sha256"] != digest:
                    files[relative] = (data, digest, entries[relative]["mode"])
            if files:
                with service.feature_profile(feature_id):
                    lifecycle = service.FluiddLifecycle(app_root, manager)
                    active = feature["transaction_state"] == "active"
                    if active and not ui.perform('Disable managed feature', lifecycle.disable, confirm=lambda _message: True):
                        raise ValueError("The selected feature could not be disabled.")
                    if not ui.perform("Update owned feature components", manager.transact_feature_components, feature_id, files, version=feature["version"],
                                                               confirm=lambda _message: True):
                        raise ValueError("The selected runtime update did not complete.")
                    if active and not ui.perform('Activate managed feature', lifecycle.activate, confirm=lambda _message: True):
                        raise ValueError("The selected feature could not be reactivated.")
        # A previous attempt may have stopped the service before interruption.
        # Restore its recorded state only after the scoped update completes.
        current = _read_managed_registry(app_root, bootstrap)["features"][feature_id]
        if pending["was_active"] and current["transaction_state"] == "disabled":
            with service.feature_profile(feature_id):
                if not service.activate_procd(app_root, manager, confirm=lambda _message: True):
                    raise ValueError("The selected service could not be restored.")
        direct.finish_refresh(bootstrap, root, component, commit)


def _restart_direct(app_root, ui):
    timing = getattr(ui, "_active_operation_timing", None)
    if timing:
        started, input_before = timing
        now = time.perf_counter()
        # Exclude confirmation waits while keeping the original monotonic clock.
        adjusted = started + max(0.0, ui.input_wait_seconds - input_before)
        os.environ["STOCK_FIRST_OPERATION_STARTED"] = repr(min(now, adjusted))
    try:
        os.execv(sys.executable, [sys.executable, "-S", "-B",
            os.path.join(app_root, "bin", "stock-first-direct-launch.py"), "--menu"])
    finally:
        os.environ.pop("STOCK_FIRST_OPERATION_STARTED", None)


def _static_maintenance_status(recovery, manager):
    """Check current native state for file-only or non-actuating maintenance."""
    try:
        status = manager.state_probe()
    except Exception as error:
        return False, str(error)
    return recovery.evaluate_static_uninstall_status(status)


def _stock_mode_manager(recovery, app_root, ui, bootstrap):
    """Use the static gate only for Stock Mode's non-actuating steps."""
    class StockModeManager(recovery.RecoveryManager):
        def _activity_status(self):
            return _static_maintenance_status(recovery, self)

    return StockModeManager(app_root, ui, bootstrap_module=bootstrap)


def _disable_stock_features(manager, recovery, ui):
    """Disable owned services before requesting any separate native macro reload.

    The retained recovery implementation also remains usable independently.
    Reuse its ownership, handlers, journal and postcondition checks here.
    """
    import secrets
    import importlib.util
    core = manager.bootstrap
    # No mutation is authorized by this preliminary read; the retained path
    # rechecks under its lock when no active add-ons need disabling.
    if not manager._active_features(manager._validate_installation()):
        return None
    with core.operation_lock(manager.udisk_root):
        manager._require_no_owned_exchange()
        registry = manager._verify_preconditions()
        active = manager._active_features(registry)
        if not active:
            return None
        if not ui.confirm(recovery.REVERT_CONFIRMATION):
            ui.final_result("Operation cancelled", "The Helper Script installation is unchanged.")
            return False
        if not manager._record_library_event("recovery", {"state": "started", "mode": "revert-to-stock"}):
            raise recovery.RecoveryError("The Revert operation could not be recorded in private history.")
        started = time.monotonic()
        for index, (feature_id, feature) in enumerate(active):
            ui.progress("Disabling registered {} feature...".format(feature_id))
            if feature_id == "timelapse":
                # Its verified coordinator restarts only native Moonraker.
                coordinator = manager._timelapse_coordinator()
                if coordinator.disable(_lock_held=True) is not True:
                    return False
                registry = coordinator._registry()
                continue
            lifecycle = {"schema": 1, "transaction": secrets.token_hex(16),
                "operation": "disable", "feature": feature_id, "phase": "prepared",
                "prior_registry_digest": core.registry_digest(registry),
                "prior_feature": json.loads(json.dumps(feature)),
                "runtime": feature.get("runtime"),
                "port": recovery.frontend_recovery_port(feature_id, feature),
                "package_sha256": feature.get("runtime", {}).get("package_sha256", "0" * 64)}
            manager._write_lifecycle_journal(lifecycle)
            if manager.handlers[feature_id](feature_id, feature, manager.app_root) is not True:
                raise recovery.RecoveryError("Feature disablement was not verified: " + feature_id)
            if feature_id == "camera":
                service = _verified_core_component(manager.app_root, core, registry,
                                                  "scripts/stock-first-feature-service.py")
                service.restore_camera_route(manager.app_root, feature)
                saved = service.update_camera_record_enabled(manager.app_root, False)
                if isinstance(saved, dict):
                    feature["webcam"] = saved
            replacement = json.loads(json.dumps(registry))
            replacement["features"][feature_id]["transaction_state"] = "disabled"
            replacement["features"][feature_id].pop("runtime", None)
            if "service_resources" in replacement["features"][feature_id]:
                replacement["features"][feature_id]["service_resources"] = []
            core.atomic_registry_update(os.path.join(manager.app_root, core.REGISTRY_NAME),
                manager.app_root, replacement, core.registry_digest(replacement))
            registry = replacement
            # Each verified publication is a separate recoverable step.
            manager._clear_lifecycle_journal()
            reporter = getattr(ui, "operation_progress", None)
            if callable(reporter):
                reporter("Revert to Stock", feature_id, "Feature disabled",
                    elapsed=time.monotonic() - started, completed=index + 1,
                    total=len(active), finished=True)
        manager._verify_postconditions()
        if not manager._record_library_event("recovery", {"state": "addons-disabled", "mode": "revert-to-stock"}):
            raise recovery.RecoveryError("The verified add-on state could not be recorded.")
    return True


def _run_stock_mode(manager, recovery, ui):
    disabled = _disable_stock_features(manager, recovery, ui)
    if disabled is False:
        return False
    # The retained recovery path handles registered native macro removal and
    # requires a separate authorized reload. Never report that as complete early.
    if disabled:
        def confirm(message):
            return True if message == recovery.REVERT_CONFIRMATION else ui.confirm(message)
        return manager.revert_to_stock(confirm=confirm)
    return manager.revert_to_stock()


def _reload_klipper_with_cfs_guard(manager, reload_action):
    safe, reason = manager._activity_status()
    if not safe:
        raise ValueError("Native Klipper reload is blocked: " + reason)
    return reload_action()


def _uninstall_direct(manager, app_root, bootstrap):
    loader = sys.modules.get("stock_first_direct_loader")
    if not loader or not loader.core_path("scripts/stock-first-direct-uninstall.py"):
        return manager.complete_uninstall()
    registry = _read_managed_registry(app_root, bootstrap)
    cleanup = _verified_core_component(app_root, bootstrap, registry,
                                       "scripts/stock-first-direct-uninstall.py")
    direct = _verified_core_component(app_root, bootstrap, registry,
                                      "scripts/stock-first-direct.py")
    updates = _verified_core_component(app_root, bootstrap, registry,
                                       "scripts/stock-first-git-updates.py")
    runtime_module = _verified_core_component(app_root, bootstrap, registry,
                                             "scripts/stock-first-git-runtime.py")
    runtime = runtime_module.installed(bootstrap, app_root, registry)
    if not runtime:
        raise ValueError("The verified Git runtime is unavailable; Git state was preserved.")
    base = os.path.dirname(app_root)
    store = direct.DirectStore(bootstrap, updates, os.path.join(base, cleanup.STATE), runtime)
    return cleanup.run(manager, bootstrap, store, _modular_library(app_root, bootstrap, registry), loader)


def _read_managed_registry(app_root, bootstrap):
    path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
    bootstrap.secure_file(path)
    registry = bootstrap.load_json_unique(path)
    bootstrap.validate_registry_data(registry, app_root, verify_files=False)
    return registry


def _helixscreen_plan(ui):
    """Prepare a separate-desktop command without connecting or changing the printer."""
    try:
        # The menu engine verifies the installed helper before use.
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        bootstrap = _load_operation_engine(root)
        registry = _read_managed_registry(root, bootstrap)
        plan = _verified_core_component(root, bootstrap, registry, "scripts/stock-first-helixscreen-plan.py",
                                        module="helixscreen")
        ui.line("Use the independent Linux x86_64 desktop installation. The native screen stays unchanged.")
        ui.line("On the desktop, download tools/helixscreen_remote_plan.py from the project repository.")
        ui.line("https://github.com/sw3defy/Creality-Helper-Script-K2-Plus/blob/development/stock-first/tools/helixscreen_remote_plan.py")
        ui.line("Requires glibc 2.31 or newer and libusb-1.0.")
        ui.line("Install on the desktop: python3 helixscreen_remote_plan.py install --download")
        ui.line("Check on the desktop: python3 helixscreen_remote_plan.py check")
        ui.line("Enter the printer hostname or IP for a launch command, or press Enter to return.")
        host = ui._read()
        if not host or not host.strip():
            return
        import shlex
        plan.moonraker_endpoint(host.strip())
        ui.line("Run on the separate desktop:")
        ui.line(shlex.join(["python3", "helixscreen_remote_plan.py", "launch", host.strip()]))
        ui.line("To detach the installation and preserve settings: python3 helixscreen_remote_plan.py remove")
        ui.line("The native screen stays unchanged. Desktop authentication and parity remain unverified.")
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("WARN", str(error))


def _entware_action(ui, app_root, bootstrap):
    try:
        registry = _read_managed_registry(app_root, bootstrap)
        entware = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-entware.py",
                                           module="entware")
        recovery = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        feature = registry["features"].get("entware")
        if not entware.compatible():
            raise ValueError("The private Entware runtime requires ARMv7 Linux.")
        action = _read_feature_action(ui, ("update", "repair", "remove") if feature else ("install",))
        if action in (None, "cancel"):
            return
        if action == "remove":
            if not ui.confirm("UNINSTALL ENTWARE\n\nRemove only the private Entware installation. "
                              "Native system packages and user backups remain. "
                              "Removal is blocked if another feature needs these packages."):
                return
            ui.perform(str("remove").capitalize() + " " + str("entware"), manager.transact_static_feature, "remove", "entware", confirm=lambda _message: True)
            ui.status("OK", "Private Entware removed; user backups remain.")
            return
        ui.line("Package selection: base, git, or git-age (Git and encryption).")
        selection = _read_feature_action(ui, ("base", "git", "git-age"))
        if selection in (None, "cancel"):
            return
        if not ui.confirm(action.upper() + " ENTWARE\n\nDownload and verify the selected packages "
                          "in the private Helper Script environment. System /opt and native packages remain unchanged."):
            return
        files = entware.build_payloads(selection != "base", with_age=selection == "git-age")
        ui.perform(str("install" if action == "install" else "update").capitalize() + " " + str("entware"), manager.transact_static_feature, "install" if action == "install" else "update",
            "entware", version="1.0.0", files=files, confirm=lambda _message: True)
        ui.status("OK", "Private Entware packages verified and installed.")
    except Exception as error:
        ui.status("FAIL", "Entware operation did not complete.")
        ui.status("WARN", str(error))


def _companion_action(ui, app_root, bootstrap, feature, selected=None):
    """Manage a pinned companion without changing native service configuration."""
    try:
        import getpass
        import warnings
        registry = _read_managed_registry(app_root, bootstrap)
        def component(relative):
            return _verified_core_component(app_root, bootstrap, registry, relative)
        service = component("scripts/stock-first-feature-service.py")
        recovery = component("scripts/stock-first-recovery.py")
        package = component("scripts/stock-first-companion-package.py")
        companions = _verified_core_component(app_root, bootstrap, registry,
                                              "scripts/stock-first-companions.py", module=feature)
        state = registry["features"].get(feature, {}).get("transaction_state", "absent")
        action = _choose_frontend_action(ui, feature, state, selected)
        if action in (None, "cancel"):
            return
        if not _confirm_feature_action(ui, feature, action):
            return
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        with service.feature_profile(feature):
            lifecycle = service.CompanionLifecycle(app_root, manager)
            if action == "install":
                private = os.path.join(os.path.dirname(app_root), "stock-first-companion-data", feature)
                key = package.private_state(private, feature, companions) if os.path.lexists(private) else None
                if not companions.check_native_readiness(package.native_request, key):
                    if os.path.lexists(private):
                        raise RuntimeError("The saved native Moonraker credentials were not accepted.")
                    with warnings.catch_warnings():
                        warnings.simplefilter("error", getpass.GetPassWarning)
                        key = getpass.getpass("Native Moonraker API key (hidden, empty cancels): ").strip()
                    if not key:
                        return
                    if not companions.check_native_readiness(package.native_request, key):
                        raise RuntimeError("Native Moonraker did not accept the supplied key.")
                ui.progress("Preparing pinned companion packages. Downloads are verified before installation.")
                result = ui.perform('Install and activate Companion', lifecycle.install_and_activate, api_key=key, confirm=lambda _message: True)
            elif action == "update":
                ui.progress("Preparing the pinned companion update.")
                result = ui.perform('Update Companion', lifecycle.update, confirm=lambda _message: True)
            elif action == "activate":
                result = ui.perform('Activate Companion', lifecycle.activate, confirm=lambda _message: True)
            elif action == "disable":
                result = ui.perform('Disable Companion', lifecycle.disable, confirm=lambda _message: True)
            elif action == "remove":
                result = ui.perform('Remove Companion', lifecycle.remove, confirm=lambda _message: True)
            elif action == "health":
                ui.status("OK" if lifecycle.health() else "WARN",
                          "Companion process and native API checked. Verify cloud pairing in the service UI.")
                return
            else:
                return
        if result:
            ui.status("OK", "Companion operation completed.")
    except (Exception, KeyboardInterrupt) as error:
        ui.status("FAIL", "Companion operation did not complete. Existing private state is preserved.")
        if isinstance(error, RuntimeError):
            ui.status("WARN", _redact_log_line(str(error)))


def _github_history_choices(entries):
    """Display only bounded, validated GitHub commit metadata."""
    import re
    if not isinstance(entries, list):
        raise ValueError("Invalid GitHub backup history.")
    choices = []
    for item in entries[:30]:
        if not isinstance(item, dict):
            continue
        sha = item.get("sha")
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            continue
        commit = item.get("commit")
        author = commit.get("author") if isinstance(commit, dict) else None
        date = author.get("date") if isinstance(author, dict) else None
        if isinstance(date, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", date):
            label = date[:16].replace("T", " ") + " UTC"
        else:
            label = "Date unavailable"
        choices.append((sha, label + " | " + sha[:12]))
    return choices


def _github_menu_action(ui):
    actions = (
        ("setup", "Set up repository access"),
        ("backup", "Create and upload backup"),
        ("history", "View backup history"),
        ("recover", "Browse backup for selective recovery"),
        ("automatic", "Configure automatic backups"),
        ("settings", "Change repository settings"),
        ("disconnect", "Disconnect GitHub backup"),
        ("preferences", "Change selected files and encryption"),
        ("disable", "Disable automatic backups"),
        ("update", "Update backup service code"),
    )
    ui.submenu([label for _action, label in actions])
    while True:
        ui.prompt()
        answer = (ui._read() or "").strip().casefold()
        if answer in ("", "0", "cancel"):
            return None
        for number, (action, _label) in enumerate(actions, 1):
            if answer in (str(number), action):
                return action
        ui.status("WARN", "Choose a listed backup action.")


def _github_action(ui, app_root, bootstrap):
    """Manage a private repository connection and the optional owned scheduler."""
    import hashlib
    import getpass
    import warnings
    try:
        registry = _read_managed_registry(app_root, bootstrap)
        def component(path):
            return _verified_core_component(app_root, bootstrap, registry, path)
        def release_files():
            sources = {
                "server.py": ("github-backup", "scripts/stock-first-github-backup.py"),
                "lib/git-backup.py": ("github-backup", "scripts/stock-first-git-backup.py"),
                "lib/formats.py": ("github-backup", "scripts/stock-first-backup-formats.py"),
                "lib/entware.py": ("entware", "scripts/stock-first-entware.py"),
                "lib/config-backup.py": ("config-backup", "scripts/stock-first-config-backup.py"),
            }
            result = {}
            for name, (owner, relative) in sources.items():
                path = _feature_component_path(app_root, bootstrap, registry, owner, relative)
                with open(path, "rb") as stream:
                    result[name] = stream.read()
            return result
        gh = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-github-backup.py", module="github-backup")
        formats = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-backup-formats.py", module="github-backup")
        entware = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-entware.py", module="entware")
        recovery = component("scripts/stock-first-recovery.py")
        service = component("scripts/stock-first-feature-service.py")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        feature = registry["features"].get("github-backup")
        action = "setup"
        follow_action = None
        if feature:
            action = _github_menu_action(ui)
        else:
            action = _read_feature_action(ui, ("setup",), ("Set up repository access",))
        if action in (None, "cancel"):
            return
        if action == "disable":
            if not ui.confirm("DISABLE GITHUB BACKUP\n\nStop automatic backups and keep the "
                              "repository connection and existing history."):
                return
            with service.feature_profile("github-backup"):
                life = service.FluiddLifecycle(app_root, manager)
                if ui.perform('Disable GitHub Configuration Backup', life.disable, confirm=lambda _message: True):
                    ui.status("OK", "Automatic GitHub backups disabled.")
            return
        if action == "disconnect":
            if not ui.confirm("DISCONNECT GITHUB BACKUP\n\nStop the backup service and remove its "
                              "owned connection files. Local and remote backup history remain."):
                return
            with service.feature_profile("github-backup"):
                life = service.FluiddLifecycle(app_root, manager)
                if ui.perform('Remove GitHub Configuration Backup', life.remove, confirm=lambda _message: True):
                    ui.status("OK", "Connection removed. Local and remote history remain.")
            return
        if action == "update":
            manager._verify_feature_scope("github-backup")
            code = release_files()
            files = {}
            for entry in feature["owned_paths"]:
                relative = entry["path"]
                with open(os.path.join(app_root, *relative.split("/")), "rb") as stream:
                    data = stream.read()
                files[relative] = (data, entry["sha256"], entry["mode"])
            for name, data in code.items():
                files["features/github-backup/" + name] = (data, hashlib.sha256(data).hexdigest(), 0o600)
            old = {e["path"]: (e["sha256"], e["mode"]) for e in feature["owned_paths"]}
            if old == {path: (value[1], value[2]) for path, value in files.items()}:
                ui.status("INFO", "The backup service already uses this release code.")
                return
            if not ui.confirm("Update only the installed GitHub backup service code? "
                              "Connection settings and credentials will be preserved."):
                return
            with service.feature_profile("github-backup"):
                life = service.FluiddLifecycle(app_root, manager)
                active = feature["transaction_state"] == "active"
                if active and not ui.perform('Disable GitHub Configuration Backup', life.disable, confirm=lambda _message: True):
                    return
                try:
                    ui.perform(str("update").capitalize() + " " + str("github-backup"), manager.transact_static_feature, "update", "github-backup", files=files,
                        version=feature["version"], confirm=lambda _message: True)
                except BaseException:
                    if active:
                        ui.perform('Activate GitHub Configuration Backup', life.activate, confirm=lambda _message: True)
                    raise
                if active:
                    ui.perform('Activate GitHub Configuration Backup', life.activate, confirm=lambda _message: True)
            ui.status("OK", "Backup service code updated; private settings were preserved.")
            return
        if action in ("setup", "settings"):
            ent = registry["features"].get("entware")
            if not ent or not entware.compatible():
                raise ValueError("Install Option 09 with its Git package first.")
            manager._verify_feature_scope("entware")
            manifest = next((e for e in ent["owned_paths"] if e["path"] == entware.MANIFEST), None)
            if not manifest or not entware.has_git(json.loads(
                    entware._owned_bytes(app_root, manifest)).get("packages")):
                raise ValueError("Install Option 09 with its Git package first.")
            ui.line("Create a private GitHub repository under your account and initialize it with a README.")
            ui.line("Create a fine-grained token limited to that repository with Contents read/write access.")
            ui.line("Enter the HTTPS URL of your private GitHub repository.")
            url = ui._read()
            if not url:
                return
            gh.repository(url.strip())
            if not ui.confirm("SET UP GITHUB BACKUP\n\nVerify private repository access with your "
                              "token and save the connection in private Helper Script storage. "
                              "No configuration will be uploaded during this step."):
                return
            if not sys.stdin.isatty():
                raise ValueError("A private interactive terminal is required for the token.")
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                token = getpass.getpass("Repository-scoped GitHub token: ")
            client = gh.GitHub(url.strip(), token)
            client.verify_private()
            old_config = gh.connection(app_root, bootstrap, registry)[0] if feature else None
            config = {"url": url.strip(), "interval_minutes": (
                old_config["interval_minutes"] if old_config else 1440),
                "on_change": old_config["on_change"] if old_config else False}
            config.update({k: old_config[k] for k in ("mode", "paths", "recovery_paths", "recipient")
                           if old_config and k in old_config})
            values = {"settings.json": json.dumps(gh.settings(config), sort_keys=True).encode(),
                      "credentials.json": json.dumps({"token": token}).encode()}
            values.update(release_files())
            identity = hashlib.sha256(b"stock-first-github-backup-v1").hexdigest()
            values["manifest.json"] = json.dumps({"schema": 1, "version": "1.0.0",
                                                   "package_sha256": identity}).encode()
            files = {"features/github-backup/" + name: (data, hashlib.sha256(data).hexdigest(), 0o600)
                     for name, data in values.items()}
            with service.feature_profile("github-backup"):
                life = service.FluiddLifecycle(app_root, manager)
                active = bool(feature and feature.get("transaction_state") == "active")
                if active and not ui.perform('Disable GitHub Configuration Backup', life.disable, confirm=lambda _message: True):
                    return
                ui.perform(str("update" if feature else "install").capitalize() + " " + str("github-backup"), manager.transact_static_feature, "update" if feature else "install",
                    "github-backup", version="1.0.0", files=files, confirm=lambda _message: True)
                if active:
                    ui.perform('Activate GitHub Configuration Backup', life.activate, confirm=lambda _message: True)
            ui.status("OK", "Private repository access verified and connection saved. "
                      "No backup uploaded.")
            if old_config and "mode" in old_config:
                return
            # Continue first-time setup with file selection and the separately
            # confirmed initial upload. Reload ownership after installation.
            registry = _read_managed_registry(app_root, bootstrap)
            feature = registry["features"]["github-backup"]
            follow_action = "backup"
            action = "preferences"
        config, client = gh.connection(app_root, bootstrap, registry)
        if "mode" not in config and action in ("backup", "automatic"):
            follow_action, action = action, "preferences"
        def save_config(value, enable=False):
            gh.settings(value)
            with service.feature_profile("github-backup"):
                life = service.FluiddLifecycle(app_root, manager)
                active = feature.get("transaction_state") == "active"
                if active and not ui.perform('Disable GitHub Configuration Backup', life.disable, confirm=lambda _message: True):
                    raise ValueError("Automatic backup could not be stopped.")
                files = {}
                for item in feature["owned_paths"]:
                    relative = item["path"]
                    bootstrap.reject_symlink_components(os.path.join(app_root, *relative.split("/")))
                    if bootstrap._registry_entry(app_root, relative) != item:
                        raise ValueError("Backup settings changed.")
                    if relative.endswith("/settings.json"):
                        data = json.dumps(value, sort_keys=True).encode()
                    else:
                        with open(os.path.join(app_root, *relative.split("/")), "rb") as stream:
                            data = stream.read()
                    files[relative] = (data, hashlib.sha256(data).hexdigest(), item["mode"])
                ui.perform(str("update").capitalize() + " " + str("github-backup"), manager.transact_static_feature, "update", "github-backup", version="1.0.0",
                                                files=files, confirm=lambda _message: True)
                if active or enable:
                    ui.perform('Activate GitHub Configuration Backup', life.activate, confirm=lambda _message: True)

        udisk = os.path.dirname(app_root)
        if action == "preferences":
            backup = _verified_core_component(app_root, bootstrap, registry,
                "scripts/stock-first-config-backup.py", module="config-backup")
            ui.line("Backup mode: readable, encrypted, or both.")
            mode = _read_feature_action(ui, ("readable", "encrypted", "both"))
            if mode not in ("readable", "encrypted", "both"):
                return
            paths, recovery_paths, recipient = [], [], ""
            if mode in ("readable", "encrypted", "both"):
                def choose_files(label, limit, encrypted=False):
                    available, excluded = formats.scan_directory(
                        os.path.join(udisk, "printer_data", "config"), backup, encrypted=encrypted)
                    names = sorted(available)
                    ui.line("Review these files locally for secrets before selecting them. Screening is not exhaustive.")
                    for index, name in enumerate(names, 1):
                        ui.line("{}  {}".format(index, name))
                    for name, reason in sorted(excluded.items()):
                        ui.line("Excluded: {} ({})".format(name, reason))
                    ui.line("Select {} file numbers separated by commas, or 'all' after review. Enter cancels.".format(label))
                    answer = (ui._read() or "").strip()
                    if not answer:
                        return None
                    try:
                        indices = list(range(1, len(names) + 1)) if answer.lower() == "all" else [
                            int(x.strip()) for x in answer.split(",")]
                        if any(i < 1 or i > len(names) for i in indices):
                            raise ValueError()
                        selection = [names[i - 1] for i in indices]
                        formats.select_files(available, selection, limit=limit, encrypted=encrypted)
                        return selection
                    except (ValueError, IndexError):
                        raise ValueError("Choose distinct supported file numbers within the limit.")
                if mode in ("readable", "both"):
                    paths = choose_files("readable", formats.MAX_FILES)
                    if paths is None:
                        return
                if mode in ("encrypted", "both"):
                    recovery_paths = choose_files("encrypted recovery", 1024, encrypted=True)
                    if recovery_paths is None:
                        return
            if mode in ("encrypted", "both"):
                entware.age_executable(app_root, registry)
                ui.line("Enter your age X25519 public recipient. Keep the private identity off the printer.")
                recipient = formats.recipient((ui._read() or "").strip())
                ui.line("Keep a separate recovery copy of your private identity. Losing it can make backups unrecoverable.")
            value = dict(config, mode=mode, paths=paths, recovery_paths=recovery_paths, recipient=recipient)
            gh.preferences(value, formats)
            if ui.confirm("Save these backup preferences? Readable files will be uploaded only after backup is confirmed."):
                save_config(value)
                ui.status("OK", "Backup preferences saved. No configuration uploaded.")
                if follow_action:
                    config = value
                    action = follow_action
                    registry = _read_managed_registry(app_root, bootstrap)
                    feature = registry["features"]["github-backup"]
                else:
                    return
            else:
                return
        if action == "backup":
            gh.preferences(config, formats)
            if not ui.confirm("Create the selected local backups and upload them to your private GitHub repository?"):
                return
            backup = _verified_core_component(app_root, bootstrap, registry,
                "scripts/stock-first-config-backup.py", module="config-backup")
            git = _verified_core_component(app_root, bootstrap, registry,
                "scripts/stock-first-git-backup.py", module="github-backup")
            baseline = component("scripts/integrity/stock-baseline.py")
            result = gh.run_backup_v2(app_root, bootstrap, recovery, backup, git, entware, baseline, formats)
            for key, value in sorted(result.items()):
                ui.status("WARN" if "unavailable" in str(value) else "INFO", "{}: {}".format(key, value))
        elif action in ("history", "recover"):
            ui.line("History source: local, local-encrypted, readable, encrypted, or legacy.")
            origin = _read_feature_action(ui, ("local", "local-encrypted", "readable", "encrypted", "legacy"))
            if origin not in ("local", "local-encrypted", "readable", "encrypted", "legacy"):
                return
            git = _verified_core_component(app_root, bootstrap, registry,
                "scripts/stock-first-git-backup.py", module="github-backup")
            if origin == "local":
                entries = git.github_history(udisk)
                commits = [e["commit"] for e in entries]
                labels = ["Local version {} | {}".format(e["sequence"], e["commit"][:12])
                          for e in entries]
            elif origin == "local-encrypted":
                commits = gh.encrypted_history(udisk)
                labels = ["Encrypted local version {}".format(name) for name in commits]
            else:
                if not ui.confirm("Read the private GitHub backup history?"):
                    return
                entries = client.history() if origin == "legacy" else client.history_v2(origin)
                choices = _github_history_choices(entries)
                commits = [sha for sha, _label in choices]
                labels = [label for _sha, label in choices]
            if not commits:
                ui.status("INFO", "No backups found in this history.")
                return
            for index, label in enumerate(labels, 1):
                ui.line("{}  {}".format(index, label))
            if action != "recover":
                return
            ui.line("Select a backup number to prepare an Option 14 review, or Enter to cancel.")
            answer = ui._read()
            if not answer or not answer.strip().isdigit() or not 1 <= int(answer) <= len(commits):
                return
            index = int(answer)
            if origin == "local":
                with bootstrap.operation_lock(udisk):
                    manager._require_no_owned_exchange()
                    manager._verify_feature_scope("entware")
                    values = git.read_github_history(udisk, index, lambda stage: entware.git_sandbox(
                        app_root, registry, stage), path_validator=formats.safe_path)
                files = {name: text.encode() for name, text in values.items()}
                formats.readable_manifest(files)
            elif origin == "legacy":
                payload = gh.validate_payload(client.read(commits[index - 1]))
                files = {name: text.encode() for name, text in payload["files"].items()}
            elif origin == "readable":
                files = client.read_v2("readable", commits[index - 1], formats)
            else:
                ciphertext = (gh.encrypted_history(udisk, index) if origin == "local-encrypted" else
                              client.read_v2("encrypted", commits[index - 1], formats)["archive.age"])
                age = entware.age_executable(app_root, registry)
                ui.line("Enter the absolute path of your root-only age identity outside the backup storage.")
                identity = (ui._read() or "").strip()
                if not identity or not os.path.isabs(identity) or os.path.commonpath((identity, udisk)) == udisk:
                    raise ValueError("Keep the recovery identity outside backup storage.")
                backup = _verified_core_component(app_root, bootstrap, registry,
                    "scripts/stock-first-config-backup.py", module="config-backup")
                files = formats.archive_files(formats.decrypt(ciphertext, identity, age), backup)
            if ui.confirm("Import these verified files for selective review in Option 14? No native files will change."):
                backup = _verified_core_component(app_root, bootstrap, registry,
                    "scripts/stock-first-config-backup.py", module="config-backup")
                baseline = component("scripts/integrity/stock-baseline.py")
                path = gh.import_review_files(files, udisk, backup, baseline._rename_noreplace)
                ui.status("OK", "Private review archive created: " + path)
        elif action == "automatic":
            gh.preferences(config, formats)
            ui.line("Enter an interval in minutes (15–10080), or Enter to cancel.")
            answer = ui._read()
            if not answer or not answer.strip().isdigit():
                return
            config["interval_minutes"] = int(answer)
            config["on_change"] = ui.confirm("Also back up after a detected configuration change?")
            gh.settings(config)
            if ui.confirm("Enable automatic local backups and private GitHub synchronization at this interval?"):
                save_config(config, enable=True)
                ui.status("OK", "Automatic backup service enabled.")
        if feature and feature.get("transaction_state") == "active":
            ui.status("INFO", "Automatic backup is enabled.")
    except Exception:
        # Exception messages may originate from credential handling or a remote API.
        ui.status("FAIL", "GitHub backup did not complete. Check the private repository, "
                  "scoped token, Entware Git and native idle safeguards.")


_K2_PUBLIC_CALIBRATION_FILES = {
    # CrealityOfficial/K2_Series_Klipper, bc0a52078ace1e4d82995e396b38457b9f441024.
    # These identify a known unsafe-to-wrap implementation only. They never
    # authorize calibration or establish which code the running process loaded.
    "extras/resonance_tester.py": "06646462b35d9797614f7937e7aa86787da4c60666a88adde4cfc0031daeff8e",
    "extras/shaper_calibrate.py": "084d9a3840611677e4b1b2aadae324d0947cf3dddfc5ba707210093267cbb8ee",
    "configfile.py": "cddc5c81125e599364c8ada6f8dc7cd57e0467c818478c6eabd1f220a3e15d06",
}


def _native_calibration_source_digest(relative):
    """Read one known native source file for display only, without following links."""
    import hashlib
    if relative not in _K2_PUBLIC_CALIBRATION_FILES:
        return None
    path = os.path.join("/usr/share/klipper/klippy", *relative.split("/"))
    try:
        if os.path.realpath(path) != path:
            return None
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_uid != 0 or
                    before.st_mode & 0o022 or before.st_nlink != 1 or
                    not 0 < before.st_size <= 256 * 1024):
                return None
            with os.fdopen(fd, "rb", closefd=False) as stream:
                data = stream.read(256 * 1024 + 1)
            after = os.fstat(fd)
            current = os.lstat(path)
            stamp = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
                               s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            if len(data) != before.st_size or stamp(before) != stamp(after) or stamp(after) != stamp(current):
                return None
            return hashlib.sha256(data).hexdigest()
        finally:
            os.close(fd)
    except (OSError, ValueError):
        return None


def _advanced_macros_action(ui, app_root, bootstrap):
    """Manage exact native registrations independently, using the calibration journal."""
    try:
        registry = _read_managed_registry(app_root, bootstrap)
        relative = "scripts/stock-first-input-calibration.py"
        cal = _verified_core_component(app_root, bootstrap, registry, relative, module="advanced-macros")
        recovery = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        udisk = os.path.dirname(app_root)
        labels = {"resonance-graphs": "Resonance Graphs", "bed-mesh-comparison": "Bed Mesh Comparison"}
        direct = sys.modules.get("stock_first_direct_loader")

        def guarded(action, pending=False):
            with bootstrap.operation_lock(udisk, allow_input_calibration_recovery=pending):
                manager._require_no_owned_exchange()
                if not pending and cal.advanced_pending(udisk):
                    raise ValueError("Recover the pending advanced macro transaction first.")
                cal._read_only_idle()
                healthy, reason = manager.native_check()
                if not healthy:
                    raise ValueError(reason)
                result = action()
                return True if result is None else result

        def payload():
            if direct and app_root == direct.APP:
                path = (direct.component_path("advanced-macros", relative) or
                        direct.core_path(relative))
                selected = direct.read_selected(path) if path else None
                if not selected:
                    raise ValueError("The selected advanced macro source is unavailable.")
                return selected[1]
            reg = _read_managed_registry(app_root, bootstrap)
            feature = reg["features"].get("advanced-macros")
            if not feature:
                return None
            path = "features/advanced-macros/coordinator.py"
            entries = [e for e in feature["owned_paths"] if e["path"] == path]
            if len(entries) != 1 or bootstrap._registry_entry(app_root, path) != entries[0]:
                raise ValueError("The advanced macro payload is not verified.")
            return cal.read_file(os.path.join(app_root, *path.split("/")), private=True)[0]

        def selected_source():
            path = _feature_component_path(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                           "advanced-macros", relative)
            return cal.read_file(path)[0]

        while True:
            registrations = [cal.AdvancedRegistration(k) for k in labels]
            for label, reg in zip(labels.values(), registrations):
                evidence = reg.inspect()
                ui.line("{}  [{}]".format(label, "REGISTERED" if evidence else "NOT INSTALLED"))
            choice = _read_feature_action(ui, tuple(labels), list(labels.values()))
            if not choice:
                return
            reg = cal.AdvancedRegistration(choice)
            evidence = reg.inspect()
            actions = ("recover",) if evidence and evidence["state"] != "installed" else (
                ("results", "update", "remove", "reload") if evidence else
                ("install", "results", "reload"))
            if (not direct and not any(r.inspect() or r.reload_needed() is not None for r in registrations)
                    and payload() is not None):
                actions += ("remove-payload",)
            action = _read_feature_action(ui, actions)
            if not action:
                continue
            if action == "results":
                directory = (os.path.join(cal.STATE, "history") if choice == "resonance-graphs"
                             else os.path.join(reg.state, "results"))
                if os.path.isdir(directory):
                    suffix = ".spectrum" if choice == "resonance-graphs" else ".json"
                    for name in sorted(os.listdir(directory)):
                        if re.fullmatch(r"[0-9a-f]{32}" + re.escape(suffix), name):
                            ui.line(name)
                else:
                    ui.line("No retained results. Resonance graphs require a completed authorized calibration.")
                continue
            if action == "recover":
                if ui.confirm("Recover the exact interrupted macro registration without restarting native services?"):
                    ui.perform('Register or recover advanced macro', guarded, reg.recover, pending=True)
                continue
            if action == "remove-payload":
                if ui.confirm("Remove the dormant owned macro payload? Generated results remain."):
                    ui.perform(str("remove").capitalize() + " " + str("advanced-macros"), manager.transact_static_feature, "remove", "advanced-macros", confirm=lambda _m: True)
                continue
            if action == "reload":
                desired = reg.reload_needed()
                if desired is None:
                    ui.line("No native reload is pending.")
                    continue
                actual = cal.native_registration_active(reg.plugin, reg.macro)
                if actual != desired:
                    ui.line("Native Klipper reload can initialize hardware and CFS.")
                    if ui.confirm("Separately authorize one native Klipper reload, including possible CFS initialization?"):
                        ui.perform('Register or recover advanced macro', guarded, lambda: _reload_klipper_with_cfs_guard(manager, cal.reload_native))
                    continue
                ui.perform('Register or recover advanced macro', guarded, lambda: (os.unlink(reg.reload_marker), cal._sync(reg.state)))
                ui.status("OK", "Native registration state verified.")
                continue
            if action in ("remove", "update"):
                if action == "update" and cal.digest(selected_source()) == evidence["source_sha256"]:
                    ui.line("This macro already uses the selected Git revision.")
                    continue
                if ui.confirm("Remove only this macro's exact native registration and module link? Results remain."):
                    ui.perform('Register or recover advanced macro', guarded, reg.remove)
                    ui.line("Verify the separately authorized native reload. Reinstall this macro afterward to use the selected revision.")
                continue
            source = selected_source()
            cal.check_native_registration()
            cal.check_native_macro_names(choice)
            if choice == "bed-mesh-comparison":
                cal.check_native_mesh()
            plan = reg.plan(source)
            ui.line(plan["diff"])
            ui.line("The native configuration and an owned Klipper module link will change. A separate reload is required.")
            if not ui.confirm("Install this exact read-only macro registration?"):
                continue
            existing = payload()
            if existing is not None and existing != source and not (direct and app_root == direct.APP):
                if any(r.inspect() or r.reload_needed() is not None for r in registrations):
                    raise ValueError("Remove both macros and verify their reload before updating the shared payload.")
            if existing != source and not (direct and app_root == direct.APP):
                ui.perform(str("update" if existing else "install").capitalize() + " " + str("advanced-macros"), manager.transact_static_feature, "update" if existing else "install", "advanced-macros", version="1.0.0",
                    files={"features/advanced-macros/coordinator.py": (source, cal.digest(source), 0o600)},
                    confirm=lambda _m: True)
            backup = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                               "scripts/stock-first-config-backup.py", module="config-backup")
            baseline = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                                 "scripts/integrity/stock-baseline.py")
            def publish():
                if payload() != source or reg.plan(source) != plan:
                    raise ValueError("The approved registration changed.")
                backup.create_backup(udisk, os.path.join(udisk, "printer_data", "config"), baseline._rename_noreplace)
                reg.install(source, plan)
            ui.perform('Register or recover advanced macro', guarded, publish)
            ui.status("OK", "Macro registered. Verify the separately authorized native reload.")
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "Advanced macro operation stopped.")
        ui.status("WARN", str(error))


def _calibration_menu_action(ui, app_root, bootstrap):
    """Manage the owned coordinator. Native registration and reload are separate approvals."""
    try:
        registry = _read_managed_registry(app_root, bootstrap)
        relative = "scripts/stock-first-input-calibration.py"
        calibration = _verified_core_component(app_root, bootstrap, registry, relative, module="input-shapers")
        recovery = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        registration = calibration.Registration()
        udisk = os.path.dirname(app_root)
        direct = sys.modules.get("stock_first_direct_loader")

        def guarded(action):
            with bootstrap.operation_lock(udisk):
                manager._require_no_owned_exchange()
                safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
                healthy, native_reason = manager.native_check()
                if not safe or not healthy:
                    raise ValueError(reason if not safe else native_reason)
                result = action()
                return True if result is None else result

        def source_bytes():
            path = _feature_component_path(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                           "input-shapers", relative)
            return calibration.read_file(path)[0]

        def owned_source():
            if direct and app_root == direct.APP:
                return source_bytes()
            current = _read_managed_registry(app_root, bootstrap)
            entry = next((e for e in current["features"].get("input-shapers", {}).get(
                "owned_paths", []) if e["path"] == "features/input-shapers/calibration.py"), None)
            if not entry or bootstrap._registry_entry(app_root, entry["path"]) != entry:
                raise ValueError("The installed calibration payload is not verified.")
            return calibration.read_file(os.path.join(app_root, *entry["path"].split("/")), private=True)[0]

        def register(source):
            calibration.check_native_registration()
            plan = registration.plan(source)
            ui.line("Native exception: " + plan["config"] + " and " + plan["module"])
            ui.line(plan["diff"])
            ui.line("A separate native reload is required before the macro appears.")
            if not ui.confirm("Register exactly this calibration block and owned module link?"):
                return False
            return plan

        while True:
            registry = _read_managed_registry(app_root, bootstrap)
            if calibration.pending(udisk):
                ui.status("WARN", "A calibration transaction needs recovery.")
                action = _read_feature_action(ui, ("recover",), ("Recover interrupted calibration files",))
                if action and ui.confirm("Recover the interrupted calibration files without restarting native services?"):
                    ui.status("OK", calibration.recover_interrupted())
                    ui.line("Verify native runtime settings before further calibration.")
                return
            evidence = calibration.inspect_registered(app_root, registry)
            feature = None if direct and app_root == direct.APP else registry["features"].get("input-shapers")
            reload_needed = registration.reload_needed()
            ui.line("Automatically measure X and Y and save only validated input shaper settings.")
            ui.status("INFO", "Status: " + ("REGISTERED" if evidence else "NOT REGISTERED"))
            if reload_needed is not None:
                ui.line("Native configuration reload is pending verification.")
            choices = (("update", "history", "restore", "remove", "reload") if evidence else
                       ("install", "history", "reload") if not feature else
                       ("install", "history", "remove", "reload"))
            labels = {"install": "Install A Better Input Calibration", "update": "Update A Better Input Calibration",
                      "history": "View calibration results", "restore": "Restore previous calibration settings",
                      "remove": "Uninstall A Better Input Calibration",
                      "reload": "Apply or verify native configuration reload"}
            action = _read_feature_action(ui, choices, [labels[c] for c in choices])
            if action is None:
                return
            if action == "history":
                directory = os.path.join(calibration.STATE, "history")
                if not os.path.isdir(directory):
                    ui.line("No saved calibration results.")
                    continue
                for name in sorted(os.listdir(directory)):
                    if not re.fullmatch(r"[0-9a-f]{32}\.json", name):
                        continue
                    raw, _ = calibration.read_file(os.path.join(directory, name), private=True)
                    record = json.loads(raw)
                    if record.get("id") != name[:-5]:
                        raise ValueError("A calibration history entry is invalid.")
                    ui.line("{}  X {} {} Hz, Y {} {} Hz".format(record["id"],
                        record["values"]["shaper_type_x"], record["values"]["shaper_freq_x"],
                        record["values"]["shaper_type_y"], record["values"]["shaper_freq_y"]))
                continue
            if action == "restore":
                directory = os.path.join(calibration.STATE, "history")
                ids = sorted(n[:-5] for n in os.listdir(directory) if re.fullmatch(r"[0-9a-f]{32}\.json", n))
                if not ids:
                    ui.line("No saved calibration results.")
                    continue
                for index, ident in enumerate(ids, 1):
                    ui.line("{}  {}".format(index, ident))
                ui.line("Select a history number or 0 to cancel.")
                choice = ui._read()
                if not choice or not str(choice).isdigit() or not 1 <= int(choice) <= len(ids):
                    continue
                if ui.confirm("Restore the selected four input shaper settings? No motion will be requested."):
                    calibration.restore_native(ids[int(choice) - 1])
                continue
            if action == "reload":
                desired = registration.reload_needed()
                if desired is None:
                    ui.line("No native reload is pending.")
                    continue
                actual = calibration.native_registration_active()
                if actual != desired:
                    ui.line("A native Klipper reload may initialize hardware and CFS.")
                    if not ui.confirm("Separately authorize one native Klipper reload, including possible CFS initialization?"):
                        continue
                    ui.perform('Manage calibration registration', guarded, lambda: _reload_klipper_with_cfs_guard(manager, calibration.reload_native))
                    ui.line("Reload requested. Reopen this action to verify native readiness.")
                    continue
                calibration._read_only_idle()
                with bootstrap.operation_lock(udisk):
                    if registration.reload_needed() != desired or calibration.native_registration_active() != desired:
                        raise ValueError("Native reload state changed.")
                    os.unlink(registration.reload_marker)
                    calibration._sync(calibration.STATE)
                ui.status("OK", "Native registration state verified.")
                continue
            if action == "update" and evidence and calibration.digest(source_bytes()) == evidence["source_sha256"]:
                ui.line("The installed calibration is already current.")
                continue
            if action in ("remove", "update") and evidence:
                ui.line("Uninstall removes only the owned macro and link. Saved shaper settings and history are retained.")
                if not ui.confirm("Remove the exact registered native calibration block and module link?"):
                    continue
                ui.perform('Manage calibration registration', guarded, registration.remove)
                ui.line("Native reload is pending. Saved calibration settings remain.")
                if action == "update":
                    ui.line("Verify the native reload before installing the updated registration.")
                    continue
            if action == "remove":
                if feature and ui.confirm("Remove the dormant owned calibration payload? Saved settings remain."):
                    ui.perform(str("remove").capitalize() + " " + str("input-shapers"), manager.transact_static_feature, "remove", "input-shapers", confirm=lambda _m: True)
                continue
            source = source_bytes()
            plan = register(source)
            if not plan:
                continue
            feature = (None if direct and app_root == direct.APP else
                       _read_managed_registry(app_root, bootstrap)["features"].get("input-shapers"))
            if feature and {e["path"] for e in feature["owned_paths"]} != {"features/input-shapers/calibration.py"}:
                raise ValueError("The installed calibration payload has an unexpected layout.")
            if not (direct and app_root == direct.APP) and (not feature or owned_source() != source):
                files = {"features/input-shapers/calibration.py": (source, calibration.digest(source), 0o600)}
                ui.perform(str("update" if feature else "install").capitalize() + " " + str("input-shapers"), manager.transact_static_feature, "update" if feature else "install", "input-shapers",
                    version=calibration.VERSION, files=files, confirm=lambda _m: True)
            def publish():
                if owned_source() != source or registration.plan(source) != plan:
                    raise ValueError("The approved calibration registration changed.")
                backup = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                                   "scripts/stock-first-config-backup.py", module="config-backup")
                baseline = _verified_core_component(app_root, bootstrap, _read_managed_registry(app_root, bootstrap),
                                                     "scripts/integrity/stock-baseline.py")
                backup.create_backup(udisk, os.path.join(udisk, "printer_data", "config"), baseline._rename_noreplace)
                registration.install(source, plan)
            ui.perform('Manage calibration registration', guarded, publish)
            ui.status("OK", "Calibration registered. Verify the separately authorized native reload before use.")
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "Calibration operation stopped.")
        ui.status("WARN", str(error))


def _shaper_analysis_action(ui, app_root, bootstrap):
    """Review existing measurements only. No Klipper commands are issued."""
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(registry, app_root, verify_files=False)
        analysis = _verified_core_component(
            app_root, bootstrap, registry, "scripts/stock-first-shaper-analysis.py", module="input-shapers")
        names = analysis.list_exports()
        if not names:
            ui.status("WARN", "No supported existing Klipper PSD exports were found in /tmp.")
            return
        ui.line("Existing measurements only. No motion or calibration will be started.")
        for index, name in enumerate(names, 1):
            ui.line("{}  {}".format(index, name))
        ui.line("Select one or two export numbers separated by a comma, or press Enter to cancel.")
        answer = ui._read()
        if not answer or not answer.strip():
            return
        parts = [part.strip() for part in answer.split(",")]
        if (len(parts) not in (1, 2) or not all(part.isdigit() for part in parts) or
                len(set(parts)) != len(parts) or
                any(not 1 <= int(part) <= len(names) for part in parts)):
            raise ValueError("Select one or two different listed exports.")
        exports = [(names[int(part) - 1], analysis.read_export("/tmp", names[int(part) - 1]))
                   for part in parts]
        if len(exports) == 2:
            comparison = analysis.compare(exports[0][1], exports[1][1])
            ui.status("INFO", "Peak difference: {:.1f} Hz".format(comparison["peak_difference_hz"]))
        for name, rows in exports:
            result = analysis.analyze(rows)
            ui.status("INFO", "{}: peak {:.1f} Hz".format(name, result["peak_hz"]))
            for item in result["comparisons"]:
                ui.status("INFO", ("{} at {} Hz, modeled residual {:.1%}, "
                    "time spread {:.1f} ms").format(item["type"], item["frequency_hz"],
                        item["residual_power_fraction"], item["time_spread_ms"]))
        if ui.confirm("Save a private HTML comparison report? Native settings will remain unchanged."):
            path = analysis.save_report(exports, os.path.dirname(app_root))
            ui.status("OK", "Private report saved to " + path)
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "Input shaper analysis could not be completed.")
        ui.status("WARN", str(error))


def _config_backup_action(ui, app_root, bootstrap, versioned=False):
    """Create a private snapshot without changing native configuration."""
    try:
        description = (
            "Save a private local Git history bundle of the current configuration? "
            "It may contain credentials. No remote will be contacted."
            if versioned else
            "Back up the current configuration folder to a private "
            "Helper Script archive? It may contain credentials. Native files will remain unchanged.")
        if not ui.confirm(description):
            ui.status("WARN", "Configuration backup cancelled.")
            return
        udisk_root = os.path.dirname(app_root)
        with bootstrap.operation_lock(udisk_root):
            registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
            bootstrap.reject_symlink_components(registry_path)
            bootstrap.secure_file(registry_path)
            registry = bootstrap.load_json_unique(registry_path)
            bootstrap.validate_registry_data(registry, app_root, verify_files=False)
            backup = _verified_core_component(
                app_root, bootstrap, registry, "scripts/stock-first-config-backup.py", module="config-backup")
            recovery = _verified_core_component(
                app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
            baseline = _verified_core_component(
                app_root, bootstrap, registry, "scripts/integrity/stock-baseline.py")
            manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
            manager._require_no_owned_exchange()
            if os.path.lexists(manager.journal_path):
                raise RuntimeError("An interrupted recovery must be resolved first.")
            safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
            if not safe:
                raise RuntimeError(reason)
            started = last_report = time.monotonic()

            def progress(done, total, bytes_done, bytes_total):
                nonlocal last_report
                now = time.monotonic()
                if now - last_report >= 0.5 or done == total:
                    ui.operation_progress("Configuration backup", "Current configuration",
                                          "Copying files", elapsed=now - started, completed=done, total=total,
                                          bytes_done=bytes_done, bytes_total=bytes_total)
                    last_report = now

            source = os.path.join(udisk_root, "printer_data", "config")
            if versioned:
                git_backup = _verified_core_component(
                    app_root, bootstrap, registry, "scripts/stock-first-git-backup.py")
                path = ui.perform("Create Git configuration backup", git_backup.create_git_backup,
                    udisk_root, source, backup, baseline._rename_noreplace, progress=progress)
            else:
                path = ui.perform("Create configuration backup", backup.create_backup,
                    udisk_root, source, baseline._rename_noreplace, progress=progress)
        ui.status("OK", "Verified configuration backup saved to " + path)
    except Exception as error:
        ui.status("FAIL", "Configuration backup could not be verified.")
        ui.status("WARN", str(error))
    except KeyboardInterrupt:
        ui.status("WARN", "Configuration backup interrupted. Check the private backup "
                          "directory before retrying.")



def _config_restore_review_action(ui, app_root, bootstrap):
    """Prepare a private review only; never apply changes to native configuration."""
    try:
        udisk_root = os.path.dirname(app_root)
        with bootstrap.operation_lock(udisk_root):
            registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
            bootstrap.reject_symlink_components(registry_path)
            bootstrap.secure_file(registry_path)
            registry = bootstrap.load_json_unique(registry_path)
            bootstrap.validate_registry_data(registry, app_root, verify_files=False)
            def component(relative):
                owner = {"scripts/stock-first-config-backup.py": "config-backup",
                         "scripts/stock-first-config-restore.py": "config-restore"}.get(relative)
                return _verified_core_component(app_root, bootstrap, registry, relative, module=owner)
            backup = component("scripts/stock-first-config-backup.py")
            restore = component("scripts/stock-first-config-restore.py")
            import inspect
            if "respond_only" not in inspect.signature(restore.prepare_review).parameters:
                raise RuntimeError("Open Check Add-on Updates, then Manage core and feature Git releases, "
                                   "and select config-restore before reviewing this backup.")
            recovery = component("scripts/stock-first-recovery.py")
            baseline = component("scripts/integrity/stock-baseline.py")
            manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
            manager._require_no_owned_exchange()
            if os.path.lexists(manager.journal_path):
                raise RuntimeError("An interrupted recovery must be resolved first.")
            safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
            if not safe:
                raise RuntimeError(reason)
            names = restore.list_backups(backup, udisk_root)
            if not names:
                ui.status("WARN", "No private configuration backups were found.")
                return
            for index, name in enumerate(names, 1):
                ui.line("{}  {}".format(index, name))
            ui.line("Choose a backup number, or press Enter to cancel.")
            answer = ui._read()
            if not answer or not answer.strip().isdigit():
                ui.status("WARN", "Restore review cancelled.")
                return
            index = int(answer.strip()) - 1
            if not 0 <= index < len(names):
                raise RuntimeError("Choose a listed backup.")
            name = names[index]
            paths, digest = restore.inspect_backup(backup, udisk_root, name)
            for index, path in enumerate(paths, 1):
                ui.line("{}  {}".format(index, path))
            ui.line("Enter up to 16 file numbers separated by commas, or press Enter to cancel.")
            answer = ui._read()
            if not answer or not answer.strip():
                ui.status("WARN", "Restore review cancelled.")
                return
            parts = [part.strip() for part in answer.split(",")]
            if (not all(part.isdigit() for part in parts) or len(parts) > restore.MAX_SELECTION
                    or len(set(parts)) != len(parts)):
                raise RuntimeError("Choose distinct listed file numbers.")
            indices = [int(part) - 1 for part in parts]
            if any(not 0 <= i < len(paths) for i in indices) or len(set(indices)) != len(indices):
                raise RuntimeError("Choose distinct listed file numbers.")
            selected = [paths[i] for i in indices]
            respond_only = selected == ["printer.cfg"]
            if "printer.cfg" in selected and not respond_only:
                raise RuntimeError("Review the primary configuration separately for supported response-style recovery.")
            description = ("Review only the native response style from the selected backup?"
                           if respond_only else "Prepare a private review of the selected files and their current versions?")
            if not ui.confirm(description + " Native configuration will remain unchanged."):
                ui.status("WARN", "Restore review cancelled.")
                return
            source = os.path.join(udisk_root, "printer_data", "config")
            path = restore.prepare_review(backup, udisk_root, source, name, digest, selected,
                                          baseline._rename_noreplace, respond_only=respond_only)
        ui.status("OK", "Private restore review saved to " + path)
        ui.line("The private archive contains current and requested bytes and diff/ comparisons.")
        build = bootstrap.load_approved_identity(app_root)["build_fingerprint"]
        applied = ui.perform("Restore supported configuration", restore.apply_review,
            backup, bootstrap, udisk_root, source, os.path.basename(path),
            bootstrap.sha256_file(path), build,
            lambda: _static_maintenance_status(recovery, manager)[0],
            lambda message: ui.confirm("Restore the selected approved files in "
                "printer_data/config using the reviewed backup. This changes native "
                "Klipper configuration.\n" + message),
            reference_root=app_root)
        ui.status("OK" if applied else "WARN",
                  "Approved configuration restored." if applied else "Restore cancelled.")
    except (EOFError, KeyboardInterrupt):
        ui.status("WARN", "Restore review cancelled. Check the private review directory if interrupted.")
    except Exception as error:
        ui.status("FAIL", "Restore could not be verified. Check independent recovery before retrying.")
        ui.status("WARN", str(error))

def _timed_operation(ui, label, callback):
    begin = getattr(ui, "begin_timed_operation", None)
    finish = getattr(ui, "finish_timed_operation", None)
    token = begin() if callable(begin) and callable(finish) else None
    started = time.perf_counter() if token is None else None
    input_before = getattr(ui, "input_wait_seconds", 0.0)
    ui._active_operation_timing = (token[0] if token is not None else started, input_before)
    ui.operation_outcome = None
    try:
        return callback()
    finally:
        if (getattr(ui, "operation_outcome", None) in ("OK", "FAIL") and
                (label != "Uninstall Helper Script and Restore Stock" or
                 getattr(ui, "operation_outcome", None) == "FAIL") and getattr(ui, "interactive", False)):
            ui.wait_for_menu()
        ui._active_operation_timing = None
        discard = getattr(ui, "discard_pending_input", None)
        if callable(discard) and discard():
            ui.status("WARN", "Input typed ahead during the operation was ignored; "
                      "enter a fresh menu choice.")
        if token is not None:
            finish(token, label)
        else:
            elapsed = max(0.0, time.perf_counter() - started -
                          (getattr(ui, "input_wait_seconds", input_before) - input_before))
            reporter = getattr(ui, "progress", None)
            if callable(reporter):
                reporter("[TIME] {}: {:.3f}s (confirmation wait excluded)".format(
                    label, elapsed))
            if hasattr(ui, "return_to_menu_started"):
                ui.return_to_menu_started = time.perf_counter()


def _run_camera_operation(ui, choice, app_root, bootstrap, ui_module,
                          registry, statuses, selected=None):
    try:
        return _timed_operation(
            ui, "Camera operation", lambda: _frontend_menu_action(
                choice, ui, app_root, bootstrap, ui_module, registry, statuses,
                selected=selected))
    except KeyboardInterrupt:
        ui.status("WARN", "Camera action interrupted at a safe boundary; "
                  "rechecking recorded feature state before showing the menu.")
        return _refresh_frontend_statuses(
            ui_module, app_root, bootstrap, registry, statuses)


def _frontend_menu_action(choice, ui, app_root, bootstrap, ui_module,
                          registry, statuses, selected=None):
    result = (_dispatch_frontend_action(choice, ui, app_root, bootstrap, selected)
              if selected is not None else
              _dispatch_frontend_action(choice, ui, app_root, bootstrap))
    if result is _NO_STATE_CHANGE:
        return registry, statuses
    return _refresh_frontend_statuses(
        ui_module, app_root, bootstrap, registry, statuses)


def _refresh_frontend_statuses(ui_module, app_root, bootstrap, registry, statuses):
    """Refresh recorded state only; health checks are explicit menu actions."""
    statuses = dict(statuses)
    try:
        path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(path)
        bootstrap.secure_file(path)
        current = bootstrap.load_json_unique(path)
        if (current.get("schema") != 1 or
                current.get("transaction_state") != "committed" or
                not isinstance(current.get("features"), dict)):
            raise RuntimeError("Installation metadata is invalid")
        for journal in (bootstrap.CORE_UPDATE_JOURNAL, bootstrap.FEATURE_UPDATE_JOURNAL):
            if os.path.lexists(os.path.join(os.path.dirname(app_root), journal)):
                raise RuntimeError("An interrupted transaction requires recovery")
        registry = current
        statuses.update(_presentation_statuses(ui_module, registry, os.path.join(
            app_root, "scripts", "stock-first-recovery.py")))
        for number, status_reader in ((3, _fluidd_status),
                                      (4, _mainsail_status),
                                      (5, _camera_status)):
            statuses[number] = status_reader(app_root, bootstrap, registry)
    except Exception:
        registry = {}
        for number in (3, 4, 5):
            statuses[number] = "UNKNOWN"
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    statuses[31] = statuses[32] = (
        "AVAILABLE" if os.path.isfile(recovery_path) else "LOCKED")
    return registry, statuses


def _fluidd_status(app_root, bootstrap, registry):
    return _recorded_feature_status(registry, "fluidd")


def _mainsail_status(app_root, bootstrap, registry):
    return _recorded_feature_status(registry, "mainsail")


def _camera_status(app_root, bootstrap, registry):
    return _recorded_feature_status(registry, "camera")


def _recorded_feature_status(registry, feature_id):
    feature = registry.get("features", {}).get(feature_id)
    if feature is None:
        return "NOT INSTALLED"
    if isinstance(feature, dict) and feature.get("transaction_state") == "disabled":
        return "DISABLED"
    if isinstance(feature, dict) and feature.get("transaction_state") == "active":
        return "INSTALLED"
    return "UNKNOWN"


def _latest_integrity_record(app_root, registry, bootstrap):
    """Return the latest chained integrity event as historical metadata only."""
    unknown = {"result": "UNKNOWN", "scope": "UNKNOWN", "recorded_utc": None,
               "source": "UNAVAILABLE"}
    try:
        module_path = os.path.join(app_root, "scripts", "stock-first-reference.py")
        library = os.path.join(os.path.dirname(app_root), "stock-reference")
        if not os.path.isdir(library) or os.path.islink(library):
            return dict(unknown, source="NO_LIBRARY")
        relative = "scripts/stock-first-reference.py"
        core = registry.get("features", {}).get(bootstrap.CORE_FEATURE_ID, {})
        if not isinstance(core, dict) or not isinstance(core.get("owned_paths"), list):
            return unknown
        matches = [item for item in core["owned_paths"]
                   if isinstance(item, dict) and item.get("path") == relative]
        if len(matches) != 1:
            return unknown
        entry = matches[0]
        if set(entry) != {"path", "sha256", "mode", "uid", "gid"}:
            return unknown
        bootstrap.reject_symlink_components(module_path)
        bootstrap.secure_file(module_path, entry.get("mode"))
        module_info = os.lstat(module_path)
        if (module_info.st_uid != entry.get("uid") or
                module_info.st_gid != entry.get("gid") or
                stat.S_IMODE(module_info.st_mode) != entry.get("mode") or
                bootstrap.sha256_file(module_path) != entry.get("sha256")):
            return unknown
        module = load(module_path, "stock_first_reference_menu_history")
        records = module.validate_history(library)
        for record in reversed(records):
            if record.get("event") != "integrity_verification":
                continue
            details = record.get("details")
            if not isinstance(details, dict):
                return unknown
            result = details.get("result")
            code = details.get("returncode")
            if type(code) is int and result in ("PASS", "FAIL") and (
                    (result == "PASS") != (code == 0)):
                return unknown
            if type(code) is not int:
                result = "UNKNOWN"
            elif result not in ("PASS", "FAIL"):
                result = "PASS" if code == 0 else "FAIL"
            scope = details.get("scope")
            if scope not in ("operation-scoped", "comprehensive"):
                scope = "UNKNOWN"
            recorded_utc = record.get("recorded_utc")
            if not isinstance(recorded_utc, str) or not recorded_utc:
                return unknown
            return {"result": result, "scope": scope,
                    "recorded_utc": recorded_utc,
                    "source": "VALIDATED_HISTORY_NOT_CURRENT"}
        return dict(unknown, source="NO_RECORDED_CHECK")
    except Exception:
        return unknown


def _feature_runtime_healthy(app_root, lifecycle, ui=None):
    """Probe native Moonraker/Klipper once, then the feature's scoped health."""
    try:
        started = time.perf_counter()
        moonraker = load(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                         "stock_first_menu_live_moonraker")
        # server/info reports both klippy_connected and klippy_state, along
        # with native component readiness. A second Klipper socket request
        # duplicated that same readiness fact and added latency to every
        # explicit frontend health action.
        native_healthy = moonraker.probe_native_runtime(timeout=1.0)
        if ui is not None:
            ui.progress("[TIME] Native Moonraker/Klipper readiness: {:.3f}s".format(
                time.perf_counter() - started))
        if not native_healthy:
            return False
        feature_started = time.perf_counter()
        feature_healthy = lifecycle.health()
        if ui is not None:
            ui.progress("[TIME] Owned feature health: {:.3f}s".format(
                time.perf_counter() - feature_started))
        return feature_healthy
    except Exception:
        return False


def _dispatch_frontend_action(choice, ui, app_root, bootstrap, selected=None):
    handlers = {3: _fluidd_action, 4: _mainsail_action, 5: _camera_action}
    if choice not in handlers:
        raise ValueError("Not a supported frontend menu option")
    if selected is not None:
        return handlers[choice](ui, app_root, bootstrap, selected=selected)
    if choice == 3:
        return _fluidd_action(ui, app_root, bootstrap)
    if choice == 4:
        return _mainsail_action(ui, app_root, bootstrap)
    if choice == 5:
        return _camera_action(ui, app_root, bootstrap)
    raise ValueError("Not a supported frontend menu option")


def _timelapse_action(ui, app_root, bootstrap, selected=None):
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(registry, app_root, verify_files=False)
        if "timelapse" in registry["features"]:
            raise RuntimeError("The legacy native timelapse needs its independent recovery "
                               "procedure before the standalone option can be used.")
        feature_id = "timelapse-standalone"
        feature = registry["features"].get(feature_id)
        state = feature["transaction_state"] if feature else "absent"
        action = _choose_frontend_action(ui, feature_id, state, selected)
        if action in (None, "cancel"):
            return _NO_STATE_CHANGE
        if not _confirm_feature_action(ui, feature_id, action, feature.get("version") if feature else None):
            return
        recovery = _verified_core_component(
            app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        service = _verified_core_component(app_root, bootstrap, registry,
                                           "scripts/stock-first-feature-service.py")
        def execute():
            with service.feature_profile(feature_id):
                lifecycle = service.FluiddLifecycle(app_root, manager)
                if action in ("install", "update"):
                    if registry["features"].get("camera", {}).get("transaction_state") != "active":
                        raise RuntimeError("Enable Camera Support before installing Timelapse.")
                    sources = {
                        "server.py": "timelapse-standalone-server.py",
                        "component.py": "timelapse-component.py",
                        "manifest.json": "timelapse-standalone-manifest.json",
                    }
                    files = {}
                    for name, source in sources.items():
                        relative = "scripts/stock-first-feature-payload/" + source
                        path = _feature_component_path(app_root, bootstrap, registry, "timelapse", relative)
                        with open(path, "rb") as stream:
                            data = stream.read()
                        import hashlib
                        files["features/" + feature_id + "/" + name] = (
                            data, hashlib.sha256(data).hexdigest(), 0o600)
                    was_active = state == "active"
                    if was_active and not ui.perform('Disable Timelapse', lifecycle.disable, confirm=lambda _message: True):
                        return _NO_STATE_CHANGE
                    if not ui.perform(str(action).capitalize() + " " + str(feature_id), manager.transact_static_feature, action, feature_id, version="2.1.0",
                            files=files, confirm=lambda _message: True):
                        return _NO_STATE_CHANGE
                    result = (ui.perform('Activate Timelapse', lifecycle.activate, confirm=lambda _message: True)
                              if action == "install" or was_active else True)
                elif action == "activate":
                    result = ui.perform('Activate Timelapse', lifecycle.activate, confirm=lambda _message: True)
                elif action == "disable":
                    result = ui.perform('Disable Timelapse', lifecycle.disable, confirm=lambda _message: True)
                elif action == "remove":
                    result = ui.perform('Remove Timelapse', lifecycle.remove, confirm=lambda _message: True)
                else:
                    result = lifecycle.health()
            ui.status("OK" if result else "WARN", "Timelapse operation verified." if result
                      else "Timelapse operation cancelled or not verified.")
            return bool(result)
        if action == "health":
            execute()
        else:
            ui.perform(action.capitalize() + " Timelapse", execute)
    except Exception as error:
        ui.status("FAIL", "Timelapse operation failed; use independent recovery if requested.")
        ui.status("WARN", str(error))
    return _NO_STATE_CHANGE


def _camera_action(ui, app_root, bootstrap, selected=None):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("camera")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Camera ownership state is not safe to manage.")
        action = _choose_frontend_action(ui, "camera", state, selected)
        if action in (None, "cancel"):
            return _NO_STATE_CHANGE
        if not _confirm_feature_action(ui, "camera", action, feature.get("version") if feature else None):
            return
        ui.status("INFO", "Verifying selected operation...")
        service = load(service_path, "stock_first_camera_lifecycle")
        recovery = load(recovery_path, "stock_first_camera_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.CameraLifecycle(app_root, manager)
        if action == "health":
            healthy = _feature_runtime_healthy(app_root, lifecycle, ui)
            ui.status("OK" if healthy else "FAIL",
                      "Native runtime, camera process and webcam ownership passed health checks."
                      if healthy else "Camera Support is not healthy.")
            return _NO_STATE_CHANGE
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        def execute():
            if action in ("install", "activate"):
                if action == "install":
                    _native_feature_preflight(ui, app_root, bootstrap, manager)
                    printer_host = bootstrap.detect_ip_address()
                    if not printer_host or printer_host == "UNKNOWN":
                        raise RuntimeError("The printer network address could not be verified.")
                    result = ui.perform("Install " + str("camera"), _install_pinned_frontend, ui, app_root, bootstrap, registry, service,
                        "camera", lifecycle, printer_host=printer_host)
                else:
                    _native_feature_preflight(ui, app_root, bootstrap, manager)
                    result = ui.perform('Activate Camera Support', lifecycle.activate, confirm=lambda _message: True)
            elif action in ("repair",):
                _native_feature_preflight(ui, app_root, bootstrap, manager)
                printer_host = bootstrap.detect_ip_address()
                if not printer_host or printer_host == "UNKNOWN":
                    raise RuntimeError("The printer network address could not be verified.")
                relative = "features/camera/go2rtc_linux_arm"
                entries = [item for item in feature.get("owned_paths", []) if item["path"] == relative]
                binary = os.path.join(app_root, *relative.split("/"))
                bootstrap.reject_symlink_components(binary)
                if len(entries) != 1 or bootstrap._registry_entry(app_root, relative) != entries[0]:
                    raise RuntimeError("The installed camera binary differs from ownership.")
                result = ui.perform('Update Camera Support', lifecycle.update, binary, printer_host=printer_host, confirm=lambda _message: True)
            elif action == "disable":
                result = ui.perform('Disable Camera Support', lifecycle.disable, confirm=lambda _message: True)
            else:
                result = ui.perform('Remove Camera Support', lifecycle.remove, confirm=lambda _message: True)
            if result is False:
                ui.status("WARN", "Camera Support operation was cancelled; no success was reported.")
                return False
            elif ((action in ("install", "activate") or
                   (action == "repair" and state == "active")) and
                  not lifecycle.health()):
                raise RuntimeError("Camera Support failed its post-operation health check.")
            else:
                ui.status("OK", "Camera Support operation completed and its ownership state was verified.")
            return result is not False and result is not None
        ui.perform(action.capitalize() + " Camera Support", execute)
    except Exception as error:
        ui.status("FAIL", "Camera Support operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _fluidd_action(ui, app_root, bootstrap, selected=None):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("fluidd")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Fluidd ownership state is not safe to manage.")
        action = _choose_frontend_action(ui, "fluidd", state, selected)

        if action in (None, "cancel"):
            return _NO_STATE_CHANGE
        if not _confirm_feature_action(ui, "fluidd", action, feature.get("version") if feature else None):
            return
        ui.status("INFO", "Verifying selected operation...")
        service = load(service_path, "stock_first_fluidd_lifecycle")
        recovery = load(recovery_path, "stock_first_fluidd_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.FluiddLifecycle(app_root, manager)
        if action == "health":
            healthy = _feature_runtime_healthy(app_root, lifecycle, ui)
            ui.status("OK" if healthy else "FAIL",
                      "Native runtime and Fluidd process health checks passed." if healthy
                      else "Fluidd is not healthy.")
            return _NO_STATE_CHANGE
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        def execute():
            if action in ("install", "activate"):
                # Activation checks the same live prerequisites under its lock.
                archive = "/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/fluidd.zip"
                if action == "install":
                    _fluidd_native_preflight(ui, app_root, bootstrap, manager)
                    result = ui.perform("Install " + str("fluidd"), _install_pinned_frontend, ui, app_root, bootstrap, verified, service,
                                                      "fluidd", lifecycle)
                else:
                    result = ui.perform('Activate Full Fluidd', lifecycle.activate, confirm=lambda _message: True)
            elif action == "update":
                if state == "active":
                    _fluidd_native_preflight(ui, app_root, bootstrap, manager)
                archive = "/mnt/UDISK/.stock-first-staging/fluidd-v1.38.1/fluidd.zip"
                result = ui.perform('Update Full Fluidd', lifecycle.update, archive, confirm=lambda _message: True)
            elif action == "disable":
                result = ui.perform('Disable Full Fluidd', lifecycle.disable, confirm=lambda _message: True)
            else:
                result = ui.perform('Remove Full Fluidd', lifecycle.remove, confirm=lambda _message: True)
            if result is False:
                ui.status("WARN", "Fluidd operation was cancelled; no success was reported.")
                return False
            else:
                ui.status("OK", "Fluidd operation completed and its ownership state was verified.")
            return result is not False and result is not None
        ui.perform(action.capitalize() + " Full Fluidd", execute)
    except Exception as error:
        ui.status("FAIL", "Fluidd operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _mainsail_action(ui, app_root, bootstrap, selected=None):
    service_path = os.path.join(app_root, "scripts", "stock-first-feature-service.py")
    recovery_path = os.path.join(app_root, "scripts", "stock-first-recovery.py")
    phase_started = time.perf_counter()
    try:
        registry_path = os.path.join(app_root, bootstrap.REGISTRY_NAME)
        bootstrap.reject_symlink_components(registry_path)
        bootstrap.secure_file(registry_path)
        registry = bootstrap.load_json_unique(registry_path)
        if registry.get("schema") != 1 or registry.get("transaction_state") != "committed":
            raise RuntimeError("Installation metadata is invalid")
        feature = registry["features"].get("mainsail")
        state = feature.get("transaction_state") if feature else "absent"
        if state not in ("absent", "disabled", "active"):
            raise RuntimeError("Mainsail ownership state is not safe to manage.")
        _report_phase(ui, "Mainsail initial registry metadata", phase_started)
        action = _choose_frontend_action(ui, "mainsail", state, selected)

        if action in (None, "cancel"):
            return _NO_STATE_CHANGE
        if not _confirm_feature_action(ui, "mainsail", action, feature.get("version") if feature else None):
            return
        ui.status("INFO", "Verifying selected operation...")
        phase_started = time.perf_counter()
        service = load(service_path, "stock_first_mainsail_lifecycle")
        recovery = load(recovery_path, "stock_first_mainsail_lifecycle_recovery")
        manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
        lifecycle = service.MainsailLifecycle(app_root, manager)
        _report_phase(ui, "Mainsail lifecycle loading", phase_started)
        if action == "health":
            healthy = _feature_runtime_healthy(app_root, lifecycle, ui)
            ui.status("OK" if healthy else "FAIL",
                      "Native runtime and Mainsail process health checks passed." if healthy
                      else "Mainsail is not healthy.")
            return _NO_STATE_CHANGE
        phase_started = time.perf_counter()
        verified = bootstrap.load_json_unique(registry_path)
        bootstrap.validate_registry_data(verified, app_root, verify_files=False)
        if verified != registry:
            raise RuntimeError("Installation metadata changed; reopen the menu.")
        _report_phase(ui, "Mainsail operation metadata recheck", phase_started)
        def execute():
            if action in ("install", "activate"):
                # Activation checks the same live prerequisites under its lock.
                archive = "/mnt/UDISK/.stock-first-staging/mainsail-v2.19.0/mainsail.zip"
                if action == "install":
                    _native_feature_preflight(ui, app_root, bootstrap, manager, "mainsail")
                    result = ui.perform("Install " + str("mainsail"), _install_pinned_frontend, ui, app_root, bootstrap, verified, service,
                                                      "mainsail", lifecycle)
                else:
                    result = ui.perform('Activate Full Mainsail', lifecycle.activate, confirm=lambda _message: True)
            elif action == "update":
                if state == "active":
                    _native_feature_preflight(ui, app_root, bootstrap, manager, "mainsail")
                archive = "/mnt/UDISK/.stock-first-staging/mainsail-v2.19.0/mainsail.zip"
                result = ui.perform('Update Full Mainsail', lifecycle.update, archive, confirm=lambda _message: True)
            elif action == "disable":
                result = ui.perform('Disable Full Mainsail', lifecycle.disable, confirm=lambda _message: True)
            else:
                result = ui.perform('Remove Full Mainsail', lifecycle.remove, confirm=lambda _message: True)
            if result is False:
                ui.status("WARN", "Mainsail operation was cancelled; no success was reported.")
                return False
            else:
                ui.status("OK", "Mainsail operation completed and its ownership state was verified.")
            return result is not False and result is not None
        ui.perform(action.capitalize() + " Full Mainsail", execute)
    except Exception as error:
        ui.status("FAIL", "Mainsail operation failed; verify recovery before retrying.")
        ui.status("WARN", str(error))


def _choose_frontend_action(ui, feature_id, state, selected=None):
    """Render from recorded state; revalidate a selection before any action."""
    choices = (("repair" if feature_id == "camera" else "update", "disable", "remove", "health")
               if state == "active" else
               ("activate", "repair" if feature_id == "camera" else "update", "remove")
               if state == "disabled" else ("install",))
    if selected is not None:
        expected, action = selected
        if expected != state or action not in choices:
            raise RuntimeError("The feature state changed; reopen the menu.")
        return action
    if state not in ("absent", "active", "disabled"):
        raise RuntimeError("Feature ownership state is not safe to manage.")
    label = _FEATURE_LABELS[feature_id]
    verbs = {"activate": "Enable", "remove": "Uninstall", "health": "Check health"}
    labels = ["{} {}".format(verbs.get(action, action.capitalize()), label) for action in choices]
    return _read_feature_action(ui, choices, labels)


_FEATURE_LABELS = {"fluidd": "Full Fluidd", "mainsail": "Full Mainsail", "camera": "Camera Support",
                   "timelapse-standalone": "Timelapse", "octoeverywhere": "OctoEverywhere",
                   "mobileraker": "Mobileraker Companion"}


def _read_feature_action(ui, choices, labels=None):
    ui.submenu(labels or [choice.replace("-", " ").capitalize() for choice in choices])
    while True:
        ui.prompt()
        try:
            answer = ui._read()
        except (EOFError, KeyboardInterrupt):
            return None
        if answer is None:
            return None
        answer = str(answer).strip().casefold()
        if answer in ("", "0", "cancel"):
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(choices):
            return choices[int(answer) - 1]
        if answer in choices:
            return answer
        ui.status("WARN", "Choose a listed option or 0 to return.")


def _confirm_feature_action(ui, feature_id, action, version=None):
    if action == "health":
        return True
    label = _FEATURE_LABELS[feature_id]
    verb = {"activate": "Enable", "remove": "Uninstall"}.get(action, action.capitalize())
    details = {
        "install": ["Install the verified {} components.".format(label),
                    "Register and start the independently managed service."],
        "update": ["Update the verified {} components.".format(label),
                   "Restart only the affected service if required."],
        "repair": ["Repair the registered {} components.".format(label),
                   "Restart only the affected service if required."],
        "activate": ["Start the registered {} service.".format(label)],
        "disable": ["Stop only the registered {} service.".format(label),
                    "Keep its installed components available for later use."],
        "remove": ["Stop the registered {} service if it is running.".format(label),
                   "Remove its owned installation and startup entries."],
    }[action]
    if feature_id == "camera":
        details.append("Manage the registered Moonraker webcam record and the reversible "
                       "camera route in /etc/nginx/nginx.conf as required.")
    if feature_id in ("octoeverywhere", "mobileraker") and action in ("install", "activate"):
        details.append("The enabled companion can connect to its external service. Account pairing is separate.")
    if feature_id in ("fluidd", "mainsail") and action in ("install", "activate"):
        details.append("Open the web interface on port {} using native Moonraker.".format(
            4408 if feature_id == "fluidd" else 4409))
    details.append("Native printer services and unrelated features remain protected.")
    heading = verb.upper() + " " + label.upper()
    if version:
        heading += "\nInstalled version: " + str(version)
    return ui.confirm(heading + "\n\nThis operation will:\n- " +
                      "\n- ".join(details))


def _fluidd_native_preflight(ui, app_root, bootstrap, manager):
    return _native_feature_preflight(ui, app_root, bootstrap, manager, "fluidd")


def _native_feature_preflight(ui, app_root, bootstrap, manager, feature_id="camera"):
    # The lifecycle performs exact scoped ownership verification under its
    # serialized operation guard. Hashing the feature here duplicates that
    # work before confirmation and outside the transaction; keep this preflight
    # limited to live safety/native prerequisites.
    phase_started = time.perf_counter()
    status = manager.state_probe()
    recovery = load(os.path.join(app_root, "scripts", "stock-first-recovery.py"),
                    "stock_first_fluidd_preflight_recovery")
    safe, reason = recovery.evaluate_static_uninstall_status(status)
    if not safe:
        raise RuntimeError("Printer must be idle before frontend activation: " + reason)
    _report_phase(ui, "{} idle-state preflight".format(feature_id.capitalize()),
                  phase_started)
    phase_started = time.perf_counter()
    native_healthy, reason = manager.native_check()
    if not native_healthy:
        raise RuntimeError("Native services are not verified: " + reason)
    _report_phase(ui, "{} native-service preflight".format(feature_id.capitalize()),
                  phase_started)
    moonraker = load(os.path.join(app_root, "scripts", "stock-moonraker.py"),
                     "stock_first_fluidd_preflight_moonraker")
    # This operation changes only the independently owned frontend tree. The
    # native service/process checks above plus the bounded API readiness probe
    # verify the dependency without rescanning Moonraker's entire ROM source
    # tree. Comprehensive source/integrity audits remain explicit/escalation
    # actions; the feature transaction retains its scoped ownership checks.
    phase_started = time.perf_counter()
    if not moonraker.probe_native_runtime(timeout=1.0):
        raise RuntimeError("The native Moonraker API and required components are not ready.")
    _report_phase(ui, "{} Moonraker API preflight".format(feature_id.capitalize()),
                  phase_started)


def _report_phase(ui, label, phase_started):
    reporter = getattr(ui, "progress", None) if ui is not None else None
    if callable(reporter):
        reporter("[TIME] {}: {:.3f}s".format(
            label, time.perf_counter() - phase_started))


def _tail(ui, path, title):
    ui.divider()
    ui.line(title, "\033[96m")
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as stream:
            from collections import deque
            lines = deque(stream, maxlen=50)
        for line in lines:
            ui.line(_redact_log_line(line.rstrip("\n")))
    except OSError:
        ui.status("WARN", title + " is unavailable.")
    ui.divider()


def _show_features(ui, registry):
    for feature_id, feature in sorted(registry["features"].items()):
        if not isinstance(feature, dict):
            continue
        ui.status("INFO", "{} v{} — recorded state {} (runtime not checked).".format(
            feature_id, feature.get("version", "UNKNOWN"),
            feature.get("transaction_state", "UNKNOWN")))


def _firmware_summary(ui, app_root, bootstrap=None):
    path = os.path.join(app_root, "references", "approved-v3",
                        "stock-baseline-v3.json")
    try:
        with open(path, encoding="utf-8") as stream:
            baseline = json.load(stream)
        identity = baseline["identity"]
        ui.line("Approved ROM template: {}".format(
            identity.get("rom_template", "UNKNOWN")))
        ui.line("Architecture: {}".format(identity.get("architecture", "UNKNOWN")))
        ui.line("Kernel: {}".format(identity.get("kernel", "UNKNOWN")))
    except (OSError, ValueError, KeyError, TypeError):
        ui.status("WARN", "Approved firmware reference details are unavailable.")
    try:
        if bootstrap is None:
            bootstrap = load(os.path.join(app_root, "bin", "stock-first-bootstrap.py"),
                             "stock_first_firmware_summary")
        try:
            approved_identity = bootstrap.load_approved_identity(app_root)
        except Exception:
            approved_identity = None
        detected = bootstrap.detect_device_identity(
            approved_identity, system_root="/")
        ui.line("Currently detected native firmware: {} ({})".format(
            detected.get("firmware", "UNKNOWN"),
            detected.get("firmware_source", "UNKNOWN")))
        ui.line("Firmware detection: {}  |  Build validation: {}".format(
            detected.get("firmware_detection_status", "UNKNOWN"),
            detected.get("firmware_build_validation", "UNKNOWN")))
        if detected.get("firmware_warning"):
            ui.status("WARN", detected["firmware_warning"])
    except Exception:
        ui.status("WARN", "The current native firmware version is UNKNOWN.")


def _moonraker_audit(ui, app_root):
    """Show a bounded, read-only view of Moonraker config topology."""
    module_path = os.path.join(app_root, "scripts", "stock-first-moonraker-audit.py")
    try:
        audit = load(module_path, "stock_first_moonraker_audit")
        for line in audit.report(audit.inspect("/")):
            ui.line(line)
    except Exception:
        ui.status("FAIL", "Moonraker configuration topology could not be read safely.")


def _stock_moonraker(ui, app_root, bootstrap):
    """Inspect first; offer only the verified native source repair."""
    try:
        registry = _read_managed_registry(app_root, bootstrap)
        module = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-moonraker.py")
        repair = _verified_core_component(app_root, bootstrap, registry,
                                          "scripts/stock-first-native-moonraker-restore.py")
        if os.path.lexists(repair.active()):
            pointer, _ = repair.read(repair.active(), private=True)
            ident = json.loads(pointer).get("id", "")
            if not re.fullmatch(r"[0-9a-f]{32}", ident):
                raise ValueError("Invalid pending native restore identity.")
            directory = os.path.join(repair.STATE, ident)
            repair.load_journal(directory)
            if ui.confirm("Roll back the pending native source transaction? This stops and starts Moonraker."):
                with repair.locked():
                    repair.rollback(directory)
                ui.status("OK", "Recorded source state restored. Verify native readiness.")
            return
        reference = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-reference.py")
        direct = sys.modules.get("stock_first_direct_loader")
        manifest_path = (direct.core_path("references/moonraker-v0.11.0-source-manifest.json")
                         if direct and app_root == direct.APP else None)
        result = module.inspect_installed(app_root, reference_module=reference, upstream_manifest=manifest_path)
        classification = result.get("classification", "UNKNOWN OR UNVERIFIABLE")
        api_version = result.get("api_version", "UNKNOWN")
        version = result.get("moonraker_version", "UNKNOWN")
        ui.line("Moonraker classification: " + classification)
        ui.line("Detected Moonraker version: " + version)
        ui.line("Native API version: " + api_version)
        if classification == module.STOCK:
            ui.status("OK", "Original stock Moonraker is already installed; no operation was performed.")
        else:
            for reason in result.get("reasons", []):
                ui.status("WARN", reason)
            library = os.path.join(os.path.dirname(app_root), "stock-reference")
            history = reference.validate_history(library)
            identity = history[-1].get("firmware_identity_sha256", "") if history else ""
            if not re.fullmatch(r"[0-9a-f]{64}", identity):
                raise ValueError("The approved native reference identity is unavailable.")
            folder = os.path.join(library, identity)
            manifest = reference.validate_reference_manifest(folder)
            build = bootstrap.load_approved_identity(app_root)["build_fingerprint"]
            bootstrap.verify_config_restore_build(app_root, build)
            changes = repair.plan(os.path.join(folder, "original-rom"), manifest)
            if not changes:
                ui.status("WARN", "No supported native source differences were found. Service state requires separate review.")
            else:
                ui.line("Verified native source files proposed for restoration:")
                for relative, _before, _after in changes:
                    ui.line("  " + os.path.join(repair.LIVE, relative))
                def verify():
                    bootstrap.verify_config_restore_build(app_root, build)
                    current_manifest = reference.validate_reference_manifest(folder)
                    fresh = repair.plan(os.path.join(folder, "original-rom"), current_manifest)
                    if (len(fresh) != len(changes) or any(
                            a[0] != b[0] or not repair.same(a[1], b[1]) or not repair.same(a[2], b[2])
                            for a, b in zip(fresh, changes))):
                        raise ValueError("The native restore plan changed.")
                    recovery = _verified_core_component(app_root, bootstrap, registry, "scripts/stock-first-recovery.py")
                    manager = recovery.RecoveryManager(app_root, ui, bootstrap_module=bootstrap)
                    safe, reason = recovery.evaluate_static_uninstall_status(manager.state_probe())
                    if not safe:
                        raise ValueError(reason)
                if ui.perform("Restore supported configuration", repair.apply, changes, build, ui.confirm, verify):
                    ui.status("OK", "Native source restored and Moonraker/Klipper readiness verified.")
        extras = result.get("extra_paths", [])
        if extras:
            ui.status("WARN", "{} additional Moonraker path(s) were left untouched and are not adopted as stock.".format(
                len(extras)))
    except Exception as error:
        ui.status("FAIL", "Moonraker operation stopped. Check retained recovery status before retrying.")
        ui.status("WARN", str(error))


def _reference_library(ui, app_root):
    """Show references without exposing device identities or private manifests."""
    library = os.path.join(os.path.dirname(app_root), "stock-reference")
    if not os.path.isdir(library) or os.path.islink(library):
        ui.status("WARN", "No external Stock Reference Library is available.")
        return
    module_path = os.path.join(app_root, "scripts", "stock-first-reference.py")
    try:
        module = load(module_path, "stock_first_reference")
        history = module.validate_history(library)
        references = [name for name in os.listdir(library)
                      if len(name) == 64 and all(ch in "0123456789abcdef" for ch in name)]
        if not references:
            ui.status("WARN", "No device-specific reference is recorded.")
            return
        for name in sorted(references):
            module.validate_reference(os.path.join(library, name))
        ui.status("OK", "{} device-specific reference(s) and {} history event(s) passed integrity verification.".format(
            len(references), len(history)))
    except (OSError, ValueError, RuntimeError) as error:
        ui.status("FAIL", "A reference failed verification: {}".format(error))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Menu requires the installed Helper Script directory.", file=sys.stderr)
        sys.exit(2)
    try:
        sys.exit(run_fast(sys.argv[1]))
    except Exception:
        print("The Helper Script menu could not verify its installation.", file=sys.stderr)
        sys.exit(1)

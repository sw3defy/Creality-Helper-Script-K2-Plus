#!/usr/bin/env python3
"""Shared, dependency-free terminal UI for Stock First."""

import os
import stat
import sys
import time

sys.dont_write_bytecode = True


def _terminal_columns():
    """Resolve terminal width without importing the full file-copy module."""
    try:
        columns = int(os.environ.get("COLUMNS", "0"))
        if columns > 0:
            return columns
    except ValueError:
        pass
    try:
        columns = os.get_terminal_size(sys.__stdout__.fileno()).columns
        return columns if columns > 0 else 80
    except (AttributeError, OSError, ValueError):
        return 80

CYAN = "\033[96m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
DIM = "\033[90m"
RESET = "\033[0m"

SECTIONS = (
    ("01 / STOCK REFERENCE & RECOVERY LIBRARY", (1,)),
    ("02 / STOCK MOONRAKER & WEB INTERFACES", (2, 3, 4, 5)),
    ("03 / PRINTING & CALIBRATION", (11, 12)),
    ("04 / APPLICATIONS & INTEGRATIONS", (13, 14, 15, 16, 17)),
    ("05 / SYSTEM MAINTENANCE", (19, 20)),
    ("06 / DIAGNOSTICS & UPDATES", (24, 25, 26, 27, 28, 29)),
    ("07 / RECOVERY", (31, 32)),
)

FEATURES = {
    1: "Stock Reference & Recovery Library",
    2: "Install / Restore Stock Moonraker", 3: "Install / Update Full Fluidd",
    4: "Install / Update Full Mainsail", 5: "Camera Support",
    11: "Input Shaper Analysis", 12: "Standalone Timelapse",
    13: "HelixScreen", 14: "Entware Package Manager", 15: "OctoEverywhere",
    16: "Mobileraker Companion", 17: "GitHub Configuration Backup",
    19: "Backup Klipper configuration", 20: "Prepare selective configuration restore",
    24: "View Klipper log", 25: "View Moonraker log", 26: "Show installed features",
    27: "Manage Helper Script releases", 28: "Audit Moonraker configuration",
    29: "K2 Plus Firmware Inspector",
}
FEATURES[31] = "Disable All Add-ons (Stock Mode)"
FEATURES[32] = "Uninstall Helper Script and Restore Stock"


def _is_tty(stream):
    try:
        return bool(stream.isatty())
    except (AttributeError, OSError):
        return False


def _supports_unicode(stream):
    encoding = getattr(stream, "encoding", None) or "ascii"
    try:
        "\u2500\u2502\u250c\u2510\u2514\u2518".encode(encoding)
        return True
    except (LookupError, UnicodeEncodeError):
        return False


def _redact(value, key=""):
    import re
    sensitive = re.compile(r"password|secret|credential|api.?key|auth|serial|uniid|address|^ip$", re.I)
    if sensitive.search(key):
        return "[redacted]"
    if isinstance(value, dict):
        return {str(k): _redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact(v, key) for v in value]
    if isinstance(value, str):
        return value.replace("\n", " ").replace("\n", " ")[:1000]
    if value is None or type(value) in (bool, int, float):
        return value
    return repr(value)[:1000]


def _prepare_private_log(path):
    if os.path.lexists(path):
        info = os.lstat(path)
        if (not os.path.isfile(path) or os.path.islink(path) or info.st_uid != 0 or
                info.st_gid != 0 or info.st_nlink != 1 or
                stat.S_IMODE(info.st_mode) != 0o600):
            raise RuntimeError("Diagnostic log file permissions are unsafe.")
        return
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        os.fchown(fd, 0, 0)
        os.fchmod(fd, 0o600)
    finally:
        os.close(fd)


class DiagnosticLogger:
    def __init__(self, app_root, max_bytes=524288, backups=3):
        import logging.handlers
        self.directory = os.path.join(app_root, "diagnostics")
        if os.path.lexists(self.directory):
            info = os.lstat(self.directory)
            if (not os.path.isdir(self.directory) or os.path.islink(self.directory) or
                    info.st_uid != 0 or info.st_gid != 0 or
                    stat.S_IMODE(info.st_mode) != 0o700):
                raise RuntimeError("Diagnostic log directory permissions are unsafe.")
        os.makedirs(self.directory, mode=0o700, exist_ok=True)
        os.chown(self.directory, 0, 0)
        os.chmod(self.directory, 0o700)
        self.path = os.path.join(self.directory, "operations.log")
        _prepare_private_log(self.path)
        for index in range(1, backups + 1):
            rotated = self.path + "." + str(index)
            if os.path.lexists(rotated):
                info = os.lstat(rotated)
                if (not os.path.isfile(rotated) or os.path.islink(rotated) or
                        info.st_uid != 0 or info.st_gid != 0 or
                        info.st_nlink != 1 or
                        stat.S_IMODE(info.st_mode) != 0o600):
                    raise RuntimeError("Rotated diagnostic log permissions are unsafe.")
        self.logger = logging.getLogger("stock_first_diagnostics_" + str(id(self)))
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        handler = logging.handlers.RotatingFileHandler(
            self.path, maxBytes=max_bytes, backupCount=backups, encoding="utf-8")
        os.chown(self.path, 0, 0)
        os.chmod(self.path, 0o600)
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s",
                                               datefmt="%Y-%m-%dT%H:%M:%S"))
        self.logger.addHandler(handler)

    def record(self, event, details=None):
        safe = _redact(details or {})
        self.logger.info("event=%s details=%s", event, safe)
        for handler in self.logger.handlers:
            handler.flush()
            os.chmod(self.path, 0o600)

    def close(self):
        for handler in list(self.logger.handlers):
            handler.flush()
            handler.close()
            self.logger.removeHandler(handler)


class TerminalUI:
    def __init__(self, output=None, input_stream=None, input_fn=None,
                 color=None, width=None):
        self.output = output or sys.stdout
        self.input_stream = input_stream or sys.stdin
        self.input_fn = input_fn
        self.interactive = _is_tty(self.output) and _is_tty(self.input_stream)
        self.color = (self.interactive and os.environ.get("NO_COLOR") is None and
                      os.environ.get("TERM", "") != "dumb")
        if color is not None:
            self.color = (bool(color) and self.interactive and
                          os.environ.get("NO_COLOR") is None and
                          os.environ.get("TERM", "") != "dumb")
        default_width = _terminal_columns()
        self.width = max(20, min(int(width or default_width), 100))
        self.unicode = _supports_unicode(self.output)
        self._active_color = False
        self.input_wait_seconds = 0.0
        self.return_to_menu_started = None
        self.pending_operation_timing = None
        self._menu_output = None
        self.last_menu_ready_at = None
        self.menu_refresh = None

    def _write(self, text):
        if self._menu_output is not None:
            self._menu_output.append(str(text))
            return
        self.output.write(str(text))
        self.output.flush()

    def _paint(self, text, color):
        if not self.color or not color:
            return str(text)
        self._active_color = True
        return color + str(text) + RESET

    def line(self, text="", color=None):
        self._write(self._paint(text, color) + "\n")
        self._active_color = False

    def divider(self):
        glyph = "\u2500" if self.unicode else "-"
        self.line(glyph * self.width, CYAN)

    def status(self, kind, message):
        palette = {"OK": GREEN, "INFO": CYAN, "WARN": YELLOW, "FAIL": RED}
        color = palette.get(kind, None)
        self.line("[ {:<4} ] {}".format(kind, message), color)

    def progress(self, message):
        self.status("INFO", message)

    def operation_progress(self, operation, component, stage, *, elapsed=0.0,
                           completed=None, total=None, bytes_done=None,
                           bytes_total=None, speed=None, finished=False):
        """Show measured progress; never invent completion percentages."""
        parts = [str(operation), str(component), str(stage)]
        if (type(completed) is int and type(total) is int and total > 0):
            percent = max(0, min(100 if finished else 99,
                                 int(completed * 100 / total)))
            width = 20
            filled = min(width, int(percent * width / 100))
            full = "\u2588" if self.unicode else "#"
            empty = "\u2591" if self.unicode else "-"
            parts.append("[{}{}] {}%".format(full * filled, empty * (width - filled), percent))
            parts.append("Files: {} / {}".format(completed, total))
        if (type(bytes_done) is int and type(bytes_total) is int):
            parts.append("Bytes: {} / {}".format(bytes_done, bytes_total))
        if speed is not None:
            parts.append("Speed: {:.1f} MB/s".format(max(0.0, float(speed)) / (1024 * 1024)))
        parts.append("Elapsed: {:.2f}s".format(max(0.0, float(elapsed))))
        self.progress(" | ".join(parts))

    def error(self, message):
        self.status("FAIL", message)

    def operation_error(self, operation, reason, recovery=None, next_step=None):
        self.divider()
        self.line(operation.upper() + " FAILED", RED)
        self.line(reason)
        if recovery:
            self.line(recovery, YELLOW)
        if next_step:
            self.line(next_step)
        self.line("Technical details are available in the private diagnostic log.", DIM)
        self.divider()

    def final_result(self, title, explanation=None, success=False):
        self.divider()
        self.line(title.upper(), GREEN if success else (YELLOW if title == "Operation cancelled" else RED))
        if explanation:
            self.line(explanation)
        self.divider()

    def header(self, information):
        self.divider()
        self.line("Sw3Defy  |  CREALITY HELPER SCRIPT", CYAN)
        self.line("STOCK FIRST EDITION", BLUE)
        self.line("Version: {version}  |  Printer: {model}".format(
            version=information.get("version", "UNKNOWN"),
            model=information.get("model", "UNKNOWN")))
        self.line("Native model family: " + information.get("model_code", "UNKNOWN"))
        self.line("Firmware: {firmware}  |  Architecture: {architecture}".format(
            firmware=information.get("firmware", "UNKNOWN"),
            architecture=information.get("architecture", "UNKNOWN")))
        build_label = "Firmware build validation"
        if information.get("firmware_validation_source") == "APPROVED_REFERENCE":
            build_label += " (cached reference)"
        self.line(build_label + ": " + information.get(
            "firmware_validation", "UNKNOWN"))
        firmware_warning = information.get("firmware_warning")
        if firmware_warning:
            self.line("WARNING: " + firmware_warning, YELLOW)
        self.line("OS: {os} {os_version}  |  Hardware platform: {platform}".format(
            os=information.get("os", "UNKNOWN"),
            os_version=information.get("openwrt_version", "UNKNOWN"),
            platform=information.get("platform", "UNKNOWN")))
        state_label = "Printer state"
        if information.get("runtime_metadata_source") == "LIVE_MOONRAKER":
            state_label += " (live)"
        elif information.get("runtime_metadata_source") == "LAST_OBSERVED_MOONRAKER":
            state_label += " (last observed)"
        self.line("IP address: {ip}  |  {state_label}: {state}".format(
            ip=information.get("ip", "UNKNOWN"),
            state_label=state_label,
            state=information.get("state", "UNKNOWN")))
        cfs = information.get("cfs", {})
        cfs_status = cfs.get("status", "UNKNOWN")
        if not isinstance(cfs_status, str):
            cfs_status = "UNKNOWN"
        if cfs_status.startswith("CONNECTED"):
            cfs_display = "{0} {1}".format(cfs.get("units", "UNKNOWN"),
                                            cfs_status.replace("_", " "))
        else:
            cfs_display = cfs_status.replace("_", " ")
        cfs_label = "CFS"
        if information.get("runtime_metadata_source") == "LIVE_MOONRAKER":
            cfs_label += " (live)"
        elif information.get("runtime_metadata_source") == "LAST_OBSERVED_MOONRAKER":
            cfs_label += " (last observed)"
        self.line("{cfs_label}: {status}  |  CFS slots (capacity): {slots}".format(
            cfs_label=cfs_label,
            status=cfs_display, slots=cfs.get("filament_slots", "UNKNOWN")),
            GREEN if cfs_status == "CONNECTED" else YELLOW)
        stock = information.get("stock_integrity", "UNKNOWN")
        stock_label = "Stock integrity"
        if information.get("stock_integrity_source") == "NOT_RUN_THIS_SESSION":
            stock += " (no live scan at startup)"
        self.line(stock_label + ": " + stock,
                  GREEN if stock == "VERIFIED" else YELLOW)
        latest = information.get("latest_integrity_record", {})
        if isinstance(latest, dict) and latest.get("source") == "VALIDATED_HISTORY_NOT_CURRENT":
            result = latest.get("result", "UNKNOWN")
            scope = latest.get("scope", "UNKNOWN")
            recorded = latest.get("recorded_utc", "UNKNOWN")
            self.line("Latest recorded check (historical; not current): {} | scope: {} | {}".format(
                result, scope, recorded), YELLOW)
        elif isinstance(latest, dict) and latest.get("source") == "NO_RECORDED_CHECK":
            self.line("Latest recorded check: none", YELLOW)
        else:
            self.line("Latest recorded check: UNKNOWN (history unavailable or invalid)",
                      YELLOW)
        self.divider()

    def _status_color(self, status):
        if status in ("INSTALLED", "HEALTHY", "VERIFIED"):
            return GREEN
        if status in ("AVAILABLE", "UPDATE AVAILABLE", "NEEDS REPAIR",
                      "MISSING DEPENDENCY", "UNKNOWN"):
            return YELLOW
        if status == "INCOMPATIBLE":
            return RED
        return DIM

    def menu(self, information, statuses=None, *, on_prompt=None):
        # Batch the menu body, then measure after its actual terminal flush.
        # Publish the prompt before starting observations or reading input.
        render_started = time.perf_counter()
        self._menu_output = []
        try:
            self._render_menu(information, statuses)
            output = "".join(self._menu_output)
        finally:
            self._menu_output = None
        self._write(output)
        self._menu_output = []
        try:
            self._menu_prompt(render_started)
            prompt = "".join(self._menu_output)
        finally:
            self._menu_output = None
        self._write(prompt)
        self.last_menu_ready_at = time.perf_counter()
        if callable(on_prompt):
            on_prompt()
        return self.select_menu_option()

    def _render_menu(self, information, statuses=None):
        statuses = statuses or {}
        self.header(information)
        for heading, numbers in SECTIONS:
            self.line(heading, CYAN)
            for number in numbers:
                status = statuses.get(number)
                if status is None:
                    status = "READ ONLY" if number in (1, 24, 25, 26, 27, 28, 29) else "LOCKED"
                available = max(4, self.width - 18)
                feature = FEATURES[number]
                if len(feature) > available:
                    feature = feature[:max(5, available - 3)] + "..."
                label = "{:02d}) {:<{}} [{}]".format(
                    number, feature, available, status)
                color = self._status_color(status)
                if status in ("LOCKED", "READ ONLY"):
                    color = DIM
                self.line(label, color)
            self.divider()
        self.line(" 0) Exit", CYAN)
        self.line(" R) Refresh live status", DIM)

    def _menu_prompt(self, render_started):
        render_elapsed = time.perf_counter() - render_started
        message = "[TIME] Main menu render: {:.3f}s".format(render_elapsed)
        startup_started = getattr(self, "startup_started", None)
        if isinstance(startup_started, (int, float)):
            message += " | Startup through prompt: {:.3f}s".format(
                max(0.0, time.perf_counter() - startup_started))
        if self.return_to_menu_started is not None:
            returned = max(0.0, time.perf_counter() - self.return_to_menu_started)
            message += " | Return to menu: {:.3f}s".format(returned)
            self.return_to_menu_started = None
        pending = self.pending_operation_timing
        if pending is not None:
            operation_started, input_wait_before, label = pending
            total = max(0.0, time.perf_counter() - operation_started -
                        (self.input_wait_seconds - input_wait_before))
            message += " | {} total through menu ready: {:.3f}s (confirmation wait excluded)".format(
                label, total)
            self.pending_operation_timing = None
        self.status("INFO", message)
        self._write(self._paint("Select an option: ", CYAN))

    def discard_pending_input(self):
        """Discard terminal type-ahead at an operation boundary, never piped input."""
        if not self.interactive or self.input_fn is not None:
            return 0
        try:
            import select
            import termios
            fd = self.input_stream.fileno()
            if not os.isatty(fd) or not select.select([fd], [], [], 0)[0]:
                return 0
            termios.tcflush(fd, termios.TCIFLUSH)
            return 1
        except (AttributeError, ImportError, OSError, ValueError):
            return 0

    def begin_timed_operation(self):
        return time.perf_counter(), self.input_wait_seconds

    def finish_timed_operation(self, token, label):
        started, input_wait_before = token
        self.pending_operation_timing = (started, input_wait_before, label)
        self.return_to_menu_started = time.perf_counter()
        return max(0.0, time.perf_counter() - started -
                   (self.input_wait_seconds - input_wait_before))

    def report_timed_operation_without_menu(self):
        """Report a terminal operation that intentionally removes its menu."""
        pending = self.pending_operation_timing
        if pending is None:
            return None
        started, input_wait_before, label = pending
        elapsed = max(0.0, time.perf_counter() - started -
                      (self.input_wait_seconds - input_wait_before))
        self.progress("[TIME] {} total (no menu remains): {:.3f}s (confirmation wait excluded)".format(
            label, elapsed))
        self.pending_operation_timing = None
        self.return_to_menu_started = None
        return elapsed

    def _read(self):
        started = time.perf_counter()
        try:
            if self.input_fn is not None:
                return self.input_fn()
            # Avoid TextIOWrapper read-ahead on a terminal. Otherwise a line
            # typed while a long operation is running can remain in Python's
            # private buffer and become the next menu choice after tcflush.
            try:
                fd = self.input_stream.fileno()
                if self.interactive and os.isatty(fd):
                    payload = bytearray()
                    while len(payload) <= 4096:
                        char = os.read(fd, 1)
                        if not char:
                            return None if not payload else payload.decode(
                                getattr(self.input_stream, "encoding", None) or "utf-8",
                                errors="replace")
                        if char == b"\n":
                            return payload.decode(
                                getattr(self.input_stream, "encoding", None) or "utf-8",
                                errors="replace")
                        payload.extend(char)
                    raise ValueError("Terminal input line exceeds the 4096-byte limit")
            except (AttributeError, OSError, ValueError):
                if self.interactive:
                    # A stream may report TTY status without exposing a file
                    # descriptor (for example test doubles); use its reader.
                    pass
            line = self.input_stream.readline()
            if line == "":
                return None
            return line.rstrip("\n")
        finally:
            self.input_wait_seconds += max(0.0, time.perf_counter() - started)

    def confirm(self, explanation, question="Do you want to proceed: yes (y) / no (n)?"):
        """Return False for all cancellation and invalid termination paths."""
        # A destructive action must require input entered after its prompt.
        # TTY reads are byte-wise, so this also clears kernel-buffered typeahead
        # instead of leaving it hidden in TextIOWrapper for the next menu.
        self.discard_pending_input()
        self.line(explanation)
        while True:
            self._write(self._paint(question + " ", CYAN))
            self._active_color = False
            try:
                answer = self._read()
            except (EOFError, KeyboardInterrupt):
                self.line("\nOperation cancelled.", YELLOW)
                return False
            if answer is None:
                self.line("\nOperation cancelled.", YELLOW)
                return False
            answer = str(answer).strip().casefold()
            if answer in ("y", "yes"):
                return True
            if answer in ("n", "no", ""):
                return False
            self.status("WARN", "Please answer yes (y) or no (n).")

    def select_menu_option(self):
        while True:
            try:
                self._refresh_menu_while_waiting()
                answer = self._read()
            except (EOFError, KeyboardInterrupt):
                self.line("\nGoodbye.", CYAN)
                return 0
            if answer is None:
                return 0
            answer = str(answer).strip()
            if answer.casefold() == "r":
                return -1
            if answer.isdigit():
                number = int(answer, 10)
                if number == 0 or number in FEATURES:
                    return number
            self.status("WARN", "Choose a listed option from 0 to 32.")
            self._write(self._paint("Select an option: ", CYAN))

    def _refresh_menu_while_waiting(self):
        """Show completed display-only observations without blocking the prompt."""
        if not self.interactive or self.input_fn is not None or not callable(self.menu_refresh):
            return
        try:
            import select
            fd = self.input_stream.fileno()
            while callable(self.menu_refresh):
                # Give entered input priority over a background display update.
                if select.select([fd], [], [], 0.1)[0]:
                    return
                update = self.menu_refresh()
                if update is None:
                    continue
                self.menu_refresh = None
                self._menu_output = []
                try:
                    self.line()
                    self._render_menu(*update)
                    self._write(self._paint("Select an option: ", CYAN))
                    output = "".join(self._menu_output)
                finally:
                    self._menu_output = None
                self._write(output)
                return
        except (AttributeError, ImportError, OSError, ValueError):
            # Nonstandard terminals still accept input and refresh on request.
            self.menu_refresh = None


def safe_status_from_registry(registry):
    """All optional features remain locked until their own validation exists."""
    statuses = {number: "LOCKED" for number in FEATURES}
    statuses[1] = "READ ONLY"
    statuses[11] = "READ ONLY"
    statuses[13] = "READ ONLY"
    statuses[14] = "AVAILABLE"
    statuses[15] = "AVAILABLE"
    statuses[16] = "AVAILABLE"
    statuses[17] = "AVAILABLE"
    statuses[19] = "AVAILABLE"
    statuses[20] = "AVAILABLE"
    for number in (2, 24, 25, 26, 27, 28, 29):
        statuses[number] = "READ ONLY"
    return statuses

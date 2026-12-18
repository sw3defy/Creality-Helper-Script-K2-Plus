"""Passive Moonraker timelapse component. No Klipper commands are issued.

The native Moonraker component loader and authenticated endpoints are used.
The deployment and native configuration transaction are deliberately separate.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import stat
import tempfile
import time
import urllib.request
import uuid
import zipfile


SNAPSHOT = "http://127.0.0.1:1984/api/frame.jpeg?src=k2plus"
DATA_ROOT = "/mnt/UDISK/stock-first-timelapse-data"
FFMPEG = "/usr/bin/ffmpeg"
MAX_JPEG = 8 * 1024 * 1024
MAX_FRAMES = 3600
MIN_FREE = 512 * 1024 * 1024
MAX_RENDER = 512 * 1024 * 1024
SESSION = re.compile(r"^[0-9a-f]{32}$")
DEFAULTS = {
    "enabled": False, "mode": "hyperlapse", "camera": "K2 Plus",
    "autorender": False, "autorenderOnce": False, "saveframes": False,
    "hyperlapse_cycle": 30, "output_framerate": 30,
    "stream_delay_compensation": 0.0, "gcode_verbose": False,
    "parkhead": False, "parkpos": "back_left", "park_custom_pos_x": 10.0,
    "park_custom_pos_y": 10.0, "park_custom_pos_dz": 0.0,
    "park_travel_speed": 100, "park_retract_speed": 15,
    "park_extrude_speed": 15, "park_retract_distance": 1.0,
    "park_extrude_distance": 1.0, "park_time": 0.1, "fw_retract": False,
    "constant_rate_factor": 23, "pixelformat": "yuv420p",
    "time_format_code": "%Y%m%d_%H%M", "extraoutputparams": "",
    "variable_fps": False, "targetlength": 10, "variable_fps_min": 5,
    "variable_fps_max": 60, "rotation": 0, "flip_x": False, "flip_y": False,
    "duplicatelastframe": 0, "previewimage": False,
}
EDITABLE = frozenset(("enabled", "autorender", "saveframes",
                      "hyperlapse_cycle", "output_framerate"))


def settings_update(current, changes):
    """Only passive, bounded options are accepted; never accept URLs or G-code."""
    result = dict(current)
    for key, value in changes.items():
        if key not in EDITABLE:
            raise ValueError("This timelapse setting is fixed: " + str(key))
        if key in ("enabled", "autorender", "saveframes"):
            if type(value) is not bool:
                raise ValueError("Expected a boolean setting")
        elif type(value) is not int or not (1 <= value <= (3600 if key == "hyperlapse_cycle" else 60)):
            raise ValueError("Timelapse setting is outside the supported range")
        result[key] = value
    return result


def _directory(path):
    """Reject symlinked ancestors and unsafe private destination directories."""
    path = os.path.abspath(path)
    current = os.path.sep
    for part in path.split(os.path.sep)[1:]:
        current = os.path.join(current, part)
        if os.path.islink(current):
            raise ValueError("Symlink in timelapse data path")
    os.makedirs(path, mode=0o700, exist_ok=True)
    info = os.lstat(path)
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise ValueError("Unsafe timelapse data directory")
    return path


def _sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    _sync_dir(os.path.dirname(path))


def _read_private(path, limit):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                info.st_uid != os.geteuid() or info.st_mode & 0o077 or info.st_size > limit):
            raise ValueError("Unsafe timelapse data file")
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError("Timelapse data file exceeds limit")
        return data


def _replace_settings(root, settings):
    path = os.path.join(root, "settings.json")
    if os.path.lexists(path):
        _read_private(path, 8192)
    fd, temporary = tempfile.mkstemp(prefix=".settings-", dir=root)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(json.dumps({key: settings[key] for key in EDITABLE},
                                    sort_keys=True).encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        _sync_dir(root)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch_snapshot():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    with opener.open(SNAPSHOT, timeout=5) as response:
        data = response.read(MAX_JPEG + 1)
    if len(data) > MAX_JPEG or not data.startswith(b"\xff\xd8") or not data.endswith(b"\xff\xd9"):
        raise ValueError("Camera did not return a bounded JPEG")
    return data


class CaptureState:
    """Only start on an observed new print, never join an already active print."""

    def __init__(self):
        self.armed = False
        self.active = None
        self.filename = None
        self.next_frame = 0.0
        self.count = 0

    def observe(self, state, filename, enabled, now, cycle):
        events = []
        if state not in ("standby", "printing", "paused", "complete", "cancelled", "error"):
            self.armed = False
            self.active = None
            return events
        if state in ("standby", "complete", "cancelled", "error"):
            if self.active and state == "complete":
                events.append(("complete", self.active))
            self.active = None
            self.filename = None
            self.armed = bool(enabled)
            return events
        if not enabled:
            self.active = None
            self.armed = False
            return events
        if state == "printing":
            if self.active and filename != self.filename:
                self.active = None
                self.armed = False
            if not self.active and self.armed and isinstance(filename, str) and filename:
                self.active = uuid.uuid4().hex
                self.filename = filename
                self.count = 0
                self.next_frame = now
                self.armed = False
            if self.active and now >= self.next_frame and self.count < MAX_FRAMES:
                events.append(("frame", self.active))
                self.next_frame = now + cycle
        return events

    def captured(self):
        self.count += 1


class Timelapse:
    def __init__(self, config, root=DATA_ROOT):
        self.server = config.get_server()
        self.klippy = self.server.lookup_component("klippy_apis")
        self.root = _directory(root)
        self.frames = _directory(os.path.join(root, "frames"))
        self.videos = _directory(os.path.join(root, "videos"))
        self.settings = dict(DEFAULTS)
        settings_path = os.path.join(root, "settings.json")
        if os.path.lexists(settings_path):
            self.settings = settings_update(self.settings, json.loads(_read_private(settings_path, 8192)))
        self.state = CaptureState()
        self.task = None
        self.busy = False
        self.last_session = None
        self.last = {"framecount": 0, "lastframefile": ""}
        self.server.lookup_component("file_manager").register_directory(
            "timelapse", self.videos, full_access=False)
        self.server.lookup_component("file_manager").register_directory(
            "timelapse_frames", self.frames, full_access=False)
        self.server.register_notification("timelapse:timelapse_event")
        self.server.register_endpoint("/machine/timelapse/settings", ["GET", "POST"], self.web_settings)
        self.server.register_endpoint("/machine/timelapse/lastframeinfo", ["GET"], self.last_frame)
        self.server.register_endpoint("/machine/timelapse/render", ["POST"], self.web_render)
        self.server.register_endpoint("/machine/timelapse/saveframes", ["POST"], self.web_save)

    async def component_init(self):
        self.task = asyncio.create_task(self._monitor())

    async def close(self):
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    def _notify(self, event):
        self.server.send_event("timelapse:timelapse_event", event)

    def _capture(self, session, number):
        if not SESSION.fullmatch(session) or not 1 <= number <= MAX_FRAMES:
            raise ValueError("Invalid capture identity")
        if shutil.disk_usage(self.root).free < MIN_FREE + MAX_JPEG:
            raise ValueError("Insufficient free space")
        folder = _directory(os.path.join(self.frames, session))
        name = "frame{:06d}.jpg".format(number)
        _write_new(os.path.join(folder, name), fetch_snapshot())
        return name

    async def _monitor(self):
        loop = asyncio.get_running_loop()
        warned = False
        while True:
            try:
                if not self.settings["enabled"]:
                    self.state = CaptureState()
                    await asyncio.sleep(2)
                    continue
                result = await self.klippy.query_objects({"print_stats": ["state", "filename"]})
                stats = result.get("print_stats", {})
                events = self.state.observe(stats.get("state"), stats.get("filename"),
                    self.settings["enabled"], time.monotonic(), self.settings["hyperlapse_cycle"])
                for action, session in events:
                    if action == "frame":
                        if self.state.count == 0:
                            self.last = {"framecount": 0, "lastframefile": ""}
                            self.last_session = None
                        name = await loop.run_in_executor(None, self._capture, session, self.state.count + 1)
                        self.state.captured()
                        relative = session + "/" + name
                        self.last = {"framecount": self.state.count, "lastframefile": relative}
                        self._notify({"action": "newframe", "status": "success",
                                      "frame": self.state.count, "framefile": relative})
                    elif action == "complete":
                        self.last_session = session if self.state.count else None
                        if self.busy:
                            continue
                        self.busy = True
                        try:
                            if self.settings["saveframes"]:
                                await self._save(session)
                            if self.settings["autorender"]:
                                await self._render(session)
                        finally:
                            self.busy = False
                            # A new print may have started while an export ran.
                            self.state = CaptureState()
                warned = False
            except asyncio.CancelledError:
                raise
            except Exception:
                # Unknown native state never authorizes continued capture.
                self.state = CaptureState()
                if not warned:
                    logging.warning("Stock First timelapse paused after a camera or native status error")
                    warned = True
            await asyncio.sleep(2)

    async def web_settings(self, request):
        if request.get_action() == "POST":
            changes = {}
            for key in request.get_args():
                if key in ("enabled", "autorender", "saveframes"):
                    changes[key] = request.get_boolean(key)
                elif key in ("hyperlapse_cycle", "output_framerate"):
                    changes[key] = request.get_int(key)
                else:
                    raise self.server.error("Unsupported timelapse setting", 400)
            try:
                updated = settings_update(self.settings, changes)
            except ValueError as error:
                raise self.server.error(str(error), 400) from error
            _replace_settings(self.root, updated)
            self.settings = updated
            if not updated["enabled"]:
                self.state = CaptureState()
        # Mainsail also checks these UI option-list names when disabling
        # selectors; Fluidd checks the underlying setting names.
        blocked = (set(DEFAULTS) - EDITABLE) | {"modeOptions", "parkposOptions", "snapshoturl"}
        return dict(self.settings, blockedsettings=sorted(blocked))

    async def last_frame(self, request):
        return dict(self.last)

    async def _idle_session(self):
        result = await self.klippy.query_objects({"print_stats": ["state"]})
        if result.get("print_stats", {}).get("state") != "complete":
            raise self.server.error("Timelapse export requires a completed print", 409)
        if self.busy or not self.last["framecount"] or not self.last_session:
            raise self.server.error("No completed timelapse session is available", 409)
        return self.last_session

    def _frame_files(self, session):
        if not SESSION.fullmatch(session):
            raise ValueError("Invalid timelapse session")
        folder = os.path.join(self.frames, session)
        if not os.path.isdir(folder) or os.path.islink(folder):
            raise ValueError("Timelapse session directory is missing or unsafe")
        _directory(folder)
        names = sorted(os.listdir(folder))
        if not names or len(names) > MAX_FRAMES or any(
                name != "frame{:06d}.jpg".format(i + 1) for i, name in enumerate(names)):
            raise ValueError("Invalid or incomplete frame sequence")
        for name in names:
            path = os.path.join(folder, name)
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                        info.st_uid != os.geteuid() or info.st_mode & 0o077 or
                        not 4 <= info.st_size <= MAX_JPEG or stream.read(2) != b"\xff\xd8"):
                    raise ValueError("Unsafe timelapse frame")
                stream.seek(-2, os.SEEK_END)
                if stream.read(2) != b"\xff\xd9":
                    raise ValueError("Incomplete timelapse frame")
        return folder, names

    def _save_files(self, session):
        folder, names = self._frame_files(session)
        out = os.path.join(self.videos, session + "_frames.zip")
        temporary = os.path.join(self.videos, "." + session + ".partial.zip")
        if os.path.lexists(out) or os.path.lexists(temporary):
            raise ValueError("Frame archive already exists")
        size = sum(os.stat(os.path.join(folder, name), follow_symlinks=False).st_size
                   for name in names)
        if shutil.disk_usage(self.root).free < MIN_FREE + size + len(names) * 256:
            raise ValueError("Insufficient space for frame archive")
        fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as stream:
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
                for name in names:
                    archive.writestr(name, _read_private(os.path.join(folder, name), MAX_JPEG))
            stream.flush()
            os.fsync(stream.fileno())
        if os.path.lexists(out):
            raise ValueError("Frame archive appeared during export")
        os.rename(temporary, out)
        _sync_dir(self.videos)
        return {"action": "saveframes", "status": "finished", "zipfile": os.path.basename(out)}

    async def _save(self, session):
        return await asyncio.get_running_loop().run_in_executor(None, self._save_files, session)

    async def _render(self, session):
        if not os.path.isfile(FFMPEG) or not os.access(FFMPEG, os.X_OK):
            raise ValueError("FFmpeg is unavailable; frames were preserved")
        if shutil.disk_usage(self.root).free < MIN_FREE + MAX_RENDER:
            raise ValueError("Insufficient space for timelapse rendering")
        folder, _ = await asyncio.get_running_loop().run_in_executor(None, self._frame_files, session)
        output = os.path.join(self.videos, session + ".mp4")
        temporary = os.path.join(self.videos, "." + session + ".partial.mp4")
        if os.path.lexists(output) or os.path.lexists(temporary):
            raise ValueError("Timelapse output already exists")
        self._notify({"action": "render", "status": "running", "progress": 0})
        proc = await asyncio.create_subprocess_exec(FFMPEG, "-nostdin", "-v", "error", "-n",
            "-framerate", str(self.settings["output_framerate"]), "-i",
            os.path.join(folder, "frame%06d.jpg"), "-threads", "2", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-fs", str(MAX_RENDER), temporary, stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL)
        try:
            code = await asyncio.wait_for(proc.wait(), 1800)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            proc.kill()
            await proc.wait()
            raise
        if code or not os.path.isfile(temporary) or os.path.islink(temporary):
            raise ValueError("FFmpeg failed; frames were preserved")
        fd = os.open(temporary, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            header = stream.read(8)
            if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                    info.st_uid != os.geteuid() or not 8 < info.st_size < MAX_RENDER or
                    header[4:8] != b"ftyp"):
                raise ValueError("FFmpeg output is incomplete; frames were preserved")
        os.chmod(temporary, 0o600)
        with open(temporary, "rb") as stream:
            os.fsync(stream.fileno())
        if os.path.lexists(output):
            raise ValueError("Timelapse output appeared during rendering")
        os.rename(temporary, output)
        _sync_dir(self.videos)
        result = {"action": "render", "status": "success", "progress": 100,
                  "filename": os.path.basename(output)}
        self._notify(result)
        return result

    async def web_render(self, request):
        session = await self._idle_session()
        self.busy = True
        try:
            return await self._render(session)
        except ValueError as error:
            raise self.server.error(str(error), 409) from error
        finally:
            self.busy = False

    async def web_save(self, request):
        session = await self._idle_session()
        self.busy = True
        try:
            return await self._save(session)
        except ValueError as error:
            raise self.server.error(str(error), 409) from error
        finally:
            self.busy = False


def load_component(config):
    return Timelapse(config)

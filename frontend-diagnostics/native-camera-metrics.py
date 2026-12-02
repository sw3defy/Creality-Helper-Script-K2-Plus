"""Report aggregate camera process counters without device identifiers."""

import json
import os
from pathlib import Path
import time


SERVICES = {
    "cam_app", "webrtc_local", "webrtc", "go2rtc", "mjpg_streamer",
    "camera_watchdog.py", "nginx",
}


def snapshot():
    rows = {}
    for process in Path("/proc").iterdir():
        if not process.name.isdecimal():
            continue
        try:
            argv = (process / "cmdline").read_bytes().split(b"\0", 2)[:2]
            stat = (process / "stat").read_text()
            name, fields = stat[:stat.rindex(")")], stat[stat.rindex(")") + 2:].split()
            executable = name[name.index("(") + 1:]
            names = [Path(os.fsdecode(value)).name for value in argv]
            service = next((name for name in names if name in SERVICES), executable)
            if service in SERVICES:
                rows[process.name, fields[19]] = (
                    service, int(fields[11]) + int(fields[12]), int(fields[21])
                )
        except (OSError, ValueError, IndexError):
            continue
    return rows


started = time.monotonic()
before = snapshot()
time.sleep(3)
after = snapshot()
ticks = (time.monotonic() - started) * os.sysconf("SC_CLK_TCK")
page_kib = os.sysconf("SC_PAGE_SIZE") // 1024
result = {}
for service in sorted(SERVICES):
    rows = [(identity, cpu, rss) for identity, (name, cpu, rss) in after.items()
            if name == service]
    comparable = [(cpu - before[identity][1]) for identity, cpu, _ in rows
                  if identity in before]
    result[service] = {
        "processes": len(rows),
        "rssKiB": sum(rss * page_kib for _, _, rss in rows),
        "cpuPctOneCore": round(100 * sum(comparable) / ticks, 2)
        if rows and len(comparable) == len(rows) else None,
    }
print(json.dumps(result))

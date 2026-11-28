"""Run the fixed regression set in the isolated Docker command documented in docs."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = Path("/repo")
SUITES = (
    "test_moonraker_lifecycle.py",
    "test_moonraker_migration.py",
    "test_safety.py",
    "test_web_ui_camera.py",
    "test_fluidd_overlay_fixture.py",
)


def main():
    if {"lo"} != {p.name for p in Path("/sys/class/net").iterdir()}:
        raise SystemExit("Run this script in the documented network-isolated Docker container.")
    mounts = [line.split() for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    if not any(entry[4] == str(SOURCE) and "ro" in entry[5].split(",") for entry in mounts):
        raise SystemExit("Expected a read-only repository bind at /repo.")
    with tempfile.TemporaryDirectory(dir="/tmp", prefix="k2-regression-") as directory:
        stage = Path(directory)
        for name in ("scripts", "tests", "docs"):
            shutil.copytree(SOURCE / name, stage / name)
        for name in ("helper.sh", "install-maintenance.sh"):
            shutil.copyfile(SOURCE / name, stage / name)
        # Windows Git checkouts may use CRLF. Normalize only the disposable copy.
        for path in [*stage.glob("*.sh"), *(stage / "scripts").glob("*.sh")]:
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
        checks = [("installer shell syntax", ["sh", "-n", "install-maintenance.sh"])]
        checks.extend((name, [sys.executable, "-B", "tests/" + name]) for name in SUITES)
        failed = []
        for name, command in checks:
            status = subprocess.run(command, cwd=stage).returncode
            print(f"{name}: exit={status}", flush=True)
            if status:
                failed.append(name)
        if failed:
            print("Failed checks: " + ", ".join(failed), file=sys.stderr)
        return bool(failed)


if __name__ == "__main__":
    sys.exit(main())

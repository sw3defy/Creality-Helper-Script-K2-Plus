"""Run the fixed regression set in the isolated Docker command documented in docs."""
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = Path("/repo")
NORMALIZED_TEXT = {".sh", ".py", ".md", ".mjs"}
SUITES = (
    "test_moonraker_lifecycle.py",
    "test_moonraker_migration.py",
    "test_safety.py",
    "test_web_ui_camera.py",
    "test_mainsail_transaction.py",
    "test_fluidd_overlay_fixture.py",
    "test_blocked_actions.py",
    "test_safe_update_prototype.py",
)


def checkout_head():
    git = SOURCE / ".git"
    try:
        head = (git / "HEAD").read_text(encoding="ascii").strip()
        if head.startswith("ref: "):
            ref = head[5:]
            if not ref.startswith("refs/heads/") or ".." in Path(ref).parts:
                return "unavailable"
            loose = git / ref
            if loose.is_file():
                head = loose.read_text(encoding="ascii").strip()
            else:
                head = next((line.split()[0] for line in (git / "packed-refs").read_text(encoding="ascii").splitlines()
                             if line.endswith(" " + ref)), "")
        return head if re.fullmatch(r"[0-9a-f]{40,64}", head) else "unavailable"
    except (OSError, UnicodeError):
        return "unavailable"


def report_inputs(stage):
    manifest = []
    for path in sorted(stage.rglob("*")):
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest.append(f"{digest}  {path.relative_to(stage).as_posix()}\n")
    print(f"Checkout HEAD: {checkout_head()}", flush=True)
    print(f"Normalized suite inputs: {len(manifest)} files, manifest SHA-256 "
          + hashlib.sha256("".join(manifest).encode()).hexdigest(), flush=True)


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
        # Use the same text bytes on Windows and Linux. Never rewrite the checkout.
        for path in stage.rglob("*"):
            if path.is_file() and path.suffix in NORMALIZED_TEXT:
                path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
        report_inputs(stage)
        checks = [("installer shell syntax", ["sh", "-n", "install-maintenance.sh"])]
        checks.extend((name, [sys.executable, "-B", "tests/" + name]) for name in SUITES)
        failed = []
        for name, command in checks:
            result = subprocess.run(command, cwd=stage, capture_output=True, text=True, errors="replace")
            print(result.stdout, end="", flush=True)
            print(result.stderr, end="", file=sys.stderr, flush=True)
            summary = next((line for line in reversed(result.stderr.splitlines())
                            if line.startswith(("OK", "FAILED"))), "")
            skipped = re.search(r"\bskipped=(\d+)", summary)
            expected = re.search(r"\bexpected failures=(\d+)", summary)
            print(f"{name}: exit={result.returncode} skipped={skipped[1] if skipped else 0} "
                  f"expected_failures={expected[1] if expected else 0}", flush=True)
            if result.returncode:
                failed.append(name)
        if failed:
            print("Failed checks: " + ", ".join(failed), file=sys.stderr)
        return bool(failed)


if __name__ == "__main__":
    sys.exit(main())

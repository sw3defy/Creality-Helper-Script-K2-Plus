"""Service recovery without requiring a working Moonraker API before restart."""
import subprocess
import time
from moonraker_service_guard import guard, api, SERVICE, canonical_startup, observed_moonraker_pid, verify_procd

def recover_service(expected_processing, expected_service_bytes):
    if SERVICE.read_bytes() != expected_service_bytes:
        raise RuntimeError("Startup service changed; manual recovery required")
    canonical_startup()
    pid = observed_moonraker_pid()
    if pid is not None:
        verify_procd(pid)
    action = "restart" if pid is not None else "start"
    print("Moonraker service action:", action, flush=True)
    subprocess.run([str(SERVICE), action], check=True, timeout=60)
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        try:
            pid = guard()
            info = api("/server/info")
            if not info["warnings"] and api("/server/config")["config"]["file_manager"]["enable_object_processing"] is expected_processing:
                print("PASS: Service recovered; PID", pid)
                return pid
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Service recovery failed; retain pending journal and inspect logs")

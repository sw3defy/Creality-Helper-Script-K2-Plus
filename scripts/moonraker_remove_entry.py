"""Production removal entrypoint for verified Moonraker extensions."""
import subprocess
from moonraker_install import ROOT, CONFIG, MODULE, REGISTRY, verify_install, verify_processing, verify_install_intent
from moonraker_service_guard import guard, api, SERVICE, firmware_guard
from moonraker_service_recovery import recover_service
from moonraker_removal import dependency_guard, restore_owned
from moonraker_lifecycle import (
    MARKER, finish_removal, intent_for, locked, ownership, recover_interruption,
    registry_bytes, set_installed, storage_preflight,
)

def preflight():
    verify_processing(api("/server/config")["config"]["file_manager"]["enable_object_processing"])
    dependency_guard(REGISTRY, api)


def remove():
    firmware_guard()
    storage_preflight(ROOT, REGISTRY, create=True)
    with locked(ROOT):
        service = SERVICE.read_bytes()
        paths = [CONFIG, MODULE]
        recover_interruption(ROOT, REGISTRY, paths, service, guard,
                             lambda: dependency_guard(REGISTRY, api),
                             verify_install, verify_processing, recover_service, verify_install_intent)
        record, installation = ownership(ROOT)
        if record is None:
            if MARKER in registry_bytes(REGISTRY).splitlines():
                raise RuntimeError("Installed marker has no matching ownership record. Request review.")
            print("Moonraker Extensions are already unregistered.")
            return
        preflight()
        if installation is None:
            set_installed(REGISTRY, False)
            print("PASS: Adopted extensions unregistered. Existing corrections were preserved.")
            return
        verify_processing(True)
        baseline = record["baseline"]
        journal = restore_owned(ROOT, installation, paths, preflight,
                                lambda: recover_service(baseline, service),
                                lambda: verify_processing(baseline),
                                lambda: recover_service(True, service),
                                intent_for("remove", True, service, installation))
        finish_removal(ROOT, REGISTRY, paths, journal, baseline, verify_processing,
                       lambda: dependency_guard(REGISTRY, api))
        print("PASS: Owned extensions removed. Original files and both backups were preserved.")

if __name__ == "__main__":
    import sys
    try:
        remove()
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print("Removal refused: " + str(error), file=sys.stderr)
        sys.exit(1)

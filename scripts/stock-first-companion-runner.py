#!/usr/bin/env python3
"""Private entry point for the verified OctoEverywhere/Mobileraker payload."""

import base64
import importlib.util
import json
import logging
import os
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True


def main():
    if len(sys.argv) != 4 or sys.argv[1] != "--serve" or sys.argv[2] != "--feature-root":
        raise SystemExit(2)
    root = Path(sys.argv[3])
    feature = root.name
    app_root = root.parent.parent
    if feature not in ("octoeverywhere", "mobileraker"):
        raise SystemExit(2)
    state = app_root.parent / "stock-first-companion-data" / feature
    module_path = app_root / "scripts/stock-first-companion-package.py"
    spec = importlib.util.spec_from_file_location("stock_first_companion_package", module_path)
    package = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(package)
    key = package.private_state(state, feature, None)
    if key:
        original_factory = logging.getLogRecordFactory()

        def redacted_record(*args, **kwargs):
            record = original_factory(*args, **kwargs)
            message = record.getMessage()
            record.msg = message.replace(key, "[redacted]").replace(key[:6], "[redacted]")
            record.args = ()
            record.exc_info = record.exc_text = record.stack_info = None
            return record

        logging.setLogRecordFactory(redacted_record)
    os.umask(0o077)
    sys.path.insert(0, str(root / "app"))
    if feature == "mobileraker":
        sys.argv = [str(root / "app/mobileraker.py"), "-c", str(state / "Mobileraker.conf"),
                    "-l", str(state / "logs/mobileraker.log")]
        runpy.run_path(sys.argv[0], run_name="__main__")
    else:
        # Upstream accepts its settings in argv. Keep credentials in the
        # private config file and out of the OS process arguments.
        config = {"ServiceName": "stock-first-octoeverywhere",
                  "VirtualEnvPath": str(root / "runtime"), "RepoRootFolder": str(root / "app"),
                  "LocalFileStoragePath": str(state / "data"), "ConfigFolder": str(state / "config"),
                  "LogFolder": str(state / "logs"), "IsCompanion": True}
        encoded = base64.urlsafe_b64encode(json.dumps(config).encode()).decode()
        sys.argv = ["moonraker_octoeverywhere", encoded]
        runpy.run_module("moonraker_octoeverywhere", run_name="__main__")


if __name__ == "__main__":
    main()

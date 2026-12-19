#!/usr/bin/env python3
"""Offline launch configuration for isolated upstream Moonraker companions.

No launcher is enabled until a complete, verified ARMv7 bundle exists.
"""

import base64
import configparser
import hashlib
import io
import json
import posixpath
import re

RUNTIME_SHA256 = "e73a52cfa215fff9bd5ea03cbce445887288b901d7d0e15b8a9a176a4eb67cf9"
SPECS = {
    "octoeverywhere": {
        "revision": "8ae4e935e3020d7974e7b2bdd9a638265ea0baf0",
        "source_sha256": "84abb78d371a320a59a7017766f6a2207c61991865a884a33b7e884ddb1fdc3e",
        "entry": "moonraker_octoeverywhere",
        "repository": "QuinnDamerell/OctoPrint-OctoEverywhere",
    },
    "mobileraker": {
        "revision": "ae69389c602101c58421f4ab1c96a6e5b867a047",
        "source_sha256": "f37cb96dbd2d80638816c2a2a3271814d3441d12490b9348a01e82f86a51cd5c",
        "entry": "mobileraker.py",
        "repository": "Clon1998/mobileraker_companion",
    },
}
PACKAGE_SHA256 = {
    "octoeverywhere": "855ea6ff500f1b8092718e9fb566aa6c51732c499c8f124003c8c06f0753b608",
    "mobileraker": "fe5f9a7d4da2be37dca057f63aa4d07d4f5a96c7c9804d2f4bcbb034e6bd4383",
}


def package_identity(feature, wheels):
    spec = SPECS[feature]
    manifest = {"schema": 1, "feature": feature, "source": spec["revision"],
                "source_sha256": spec["source_sha256"], "runtime_sha256": RUNTIME_SHA256,
                "wheels": wheels}
    encoded = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    return manifest, hashlib.sha256(encoded).hexdigest()


def launch_plan(feature, feature_root, state_root):
    """Return isolated paths, non-secret configuration and argv without executing."""
    if feature not in SPECS:
        raise ValueError("Unknown companion.")
    for path in (feature_root, state_root):
        if not isinstance(path, str) or not path.startswith("/") or posixpath.normpath(path) != path:
            raise ValueError("Absolute normalized paths are required.")
    if posixpath.commonpath((feature_root, state_root)) in (feature_root, state_root):
        raise ValueError("Mutable companion state must be separate from installed files.")
    python = feature_root + "/runtime/bin/python3.11"
    if feature == "mobileraker":
        config = ("[general]\nlanguage: en\ninclude_snapshot: False\n\n"
                  "[printer K2 Plus]\nmoonraker_uri: ws://127.0.0.1:7125/websocket\n")
        argv = [python, "-B", feature_root + "/app/mobileraker.py", "-c",
                state_root + "/Mobileraker.conf"]
    else:
        # Upstream prints this argument. It contains paths only, never credentials.
        config = {"ServiceName": "stock-first-octoeverywhere",
                  "VirtualEnvPath": feature_root + "/runtime",
                  "RepoRootFolder": feature_root + "/app",
                  "LocalFileStoragePath": state_root + "/data",
                  "ConfigFolder": state_root + "/config", "LogFolder": state_root + "/logs",
                  "DisableMoonrakerConfigFileWrites": True, "IsCompanion": True}
        encoded = base64.urlsafe_b64encode(json.dumps(config, sort_keys=True).encode()).decode()
        argv = [python, "-B", "-m", "moonraker_octoeverywhere", encoded]
    state_files = ({"config/octoeverywhere.conf": "[companion]\nip_or_hostname = 127.0.0.1\nport = 7125\n"}
                   if feature == "octoeverywhere" else {"Mobileraker.conf": config})
    return {"argv": argv, "config": config, "state_files": state_files,
            "environment": {"HOME": state_root, "PYTHONDONTWRITEBYTECODE": "1",
                            "PYTHONNOUSERSITE": "1", "PYTHONPATH": feature_root + "/app"}}


def credential_state(feature, state_files, api_key):
    """Prepare private state content. Callers must store it outside owned files and logs."""
    if feature not in SPECS or (api_key is not None and
            (not isinstance(api_key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{16,256}", api_key))):
        raise ValueError("Invalid companion credential settings.")
    name = "config/octoeverywhere.conf" if feature == "octoeverywhere" else "Mobileraker.conf"
    section = "moonraker" if feature == "octoeverywhere" else "printer K2 Plus"
    try:
        parser = configparser.ConfigParser(interpolation=None)
        parser.read_string(state_files[name])
        if not parser.has_section(section):
            parser.add_section(section)
        if api_key is None:
            parser.remove_option(section, "moonraker_api_key")
        else:
            parser.set(section, "moonraker_api_key", api_key)
        out = io.StringIO()
        parser.write(out)
    except (KeyError, TypeError, ValueError, configparser.Error):
        raise ValueError("Invalid private companion settings.") from None
    result = dict(state_files)
    result[name] = out.getvalue()
    return result


def check_native_readiness(request, api_key=None):
    """Check a read-only native endpoint through a caller-supplied local transport."""
    if api_key is not None and (not isinstance(api_key, str) or
            not re.fullmatch(r"[A-Za-z0-9_-]{16,256}", api_key)):
        return False
    headers = {"X-Api-Key": api_key} if api_key else {}
    try:
        status, body = request("/printer/objects/query?webhooks", headers, 3.0)
        if status != 200 or not isinstance(body, bytes) or len(body) > 65536:
            return False
        return json.loads(body)["result"]["status"]["webhooks"]["state"] == "ready"
    except (OSError, ValueError, TypeError, KeyError):
        return False


def verify_input(path, expected, limit=256 * 1024 * 1024):
    """Verify a prepared archive without extracting or executing it."""
    if not isinstance(expected, str) or len(expected) != 64:
        raise ValueError("An exact SHA-256 is required.")
    digest, size = hashlib.sha256(), 0
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            size += len(chunk)
            if size > limit:
                raise ValueError("Companion input exceeds the size limit.")
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError("Companion input differs from its pinned digest.")
    return size

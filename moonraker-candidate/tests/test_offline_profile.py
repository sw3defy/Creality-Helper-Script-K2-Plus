from __future__ import annotations

import configparser
import ast
from pathlib import Path


def test_offline_profile_is_loopback_only_and_uses_isolated_paths():
    profile = Path(__file__).parents[1] / "config" / "offline-synthetic.conf"
    config = configparser.ConfigParser()
    assert config.read(profile) == [str(profile)]

    assert config["server"]["host"] == "127.0.0.1"
    assert config["server"]["port"] == "7129"
    assert config["server"]["klippy_uds_address"].startswith(
        "/tmp/stock-first-moonraker-candidate/"
    )
    assert config["authorization"]["enabled"] == "True"
    assert not config["authorization"]["trusted_clients"].strip()
    assert not config["authorization"]["cors_domains"].strip()
    assert config["machine"]["provider"] == "none"
    assert "update_manager" not in config
    assert config["file_manager"]["enable_object_processing"] == "False"
    assert config["file_manager"]["queue_gcode_uploads"] == "False"
    assert config["file_manager"]["enable_config_write_access"] == "False"
    assert "enable_unsafe_controls" not in config["machine"]
    assert config["database"]["database_path"].startswith(
        "/tmp/stock-first-moonraker-candidate/"
    )


def test_host_mutation_endpoint_registration_is_default_off():
    source = Path("moonraker/components/machine.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    machine = next(
        node for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "Machine"
    )
    init = next(
        node for node in machine.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "__init__"
    )
    guarded: set[str] = set()
    expected = {
        "/machine/reboot",
        "/machine/shutdown",
        "/machine/services/restart",
        "/machine/services/stop",
        "/machine/services/start",
        "/machine/sudo/password",
        "shutdown_machine",
        "reboot_machine",
    }
    for node in ast.walk(init):
        if not isinstance(node, ast.If) or not isinstance(node.test, ast.Call):
            continue
        call = node.test
        if not (
            isinstance(call.func, ast.Attribute)
            and call.func.attr == "getboolean"
            and len(call.args) == 2
            and isinstance(call.args[0], ast.Constant)
            and call.args[0].value == "enable_unsafe_controls"
            and isinstance(call.args[1], ast.Constant)
            and call.args[1].value is False
        ):
            continue
        for nested in ast.walk(node):
            if not isinstance(nested, ast.Call) or not isinstance(
                nested.func, ast.Attribute
            ):
                continue
            if nested.func.attr == "register_endpoint" and nested.args:
                if isinstance(nested.args[0], ast.Constant):
                    guarded.add(str(nested.args[0].value))
            if nested.func.attr == "register_remote_method" and nested.args:
                if isinstance(nested.args[0], ast.Constant):
                    guarded.add(str(nested.args[0].value))
    assert expected <= guarded

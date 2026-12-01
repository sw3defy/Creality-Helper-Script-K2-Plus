from __future__ import annotations

from types import SimpleNamespace

import pytest
from moonraker.components.klippy_apis import KlippyAPI


def make_api(calls: list[str]) -> KlippyAPI:
    api = object.__new__(KlippyAPI)

    async def wait_started() -> None:
        calls.append("ready")

    async def run_gcode(script: str) -> str:
        calls.append(script)
        return "ok"

    api.klippy = SimpleNamespace(wait_started=wait_started)
    api.server = SimpleNamespace(send_event=lambda *args: None)
    api.run_gcode = run_gcode
    return api


@pytest.mark.asyncio
async def test_default_print_start_waits_for_klippy():
    calls: list[str] = []
    api = make_api(calls)

    result = await api.start_print("sample.gcode")

    assert result == "ok"
    assert calls == [
        "ready",
        'SDCARD_PRINT_FILE FILENAME="sample.gcode"',
    ]


@pytest.mark.asyncio
async def test_explicit_readiness_opt_out_remains_available():
    calls: list[str] = []
    api = make_api(calls)

    await api.start_print("sample.gcode", wait_klippy_started=False)

    assert calls == ['SDCARD_PRINT_FILE FILENAME="sample.gcode"']

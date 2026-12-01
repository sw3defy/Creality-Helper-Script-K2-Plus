from __future__ import annotations

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest
from moonraker.components.database import (
    DATABASE_VERSION,
    SQL_DB_FILENAME,
    decode_record,
    encode_record,
)
from moonraker.components.file_manager.file_manager import FileManager
from moonraker.components.klippy_apis import KlippyAPI
from moonraker.components.machine import BaseProvider


@pytest.mark.asyncio
async def test_box_object_is_forwarded_through_generic_klippy_query():
    api = object.__new__(KlippyAPI)
    responses = []
    expected = {"box": {"state": "ready", "slots": 4}}

    async def send_request(endpoint, params, default):
        responses.append((endpoint, params))
        return {"status": expected}

    api._send_klippy_request = send_request

    result = await api.query_objects({"box": None})

    assert result == expected
    assert len(responses) == 1
    assert responses[0][1] == {"objects": {"box": None}}


@pytest.mark.asyncio
async def test_none_service_provider_refuses_host_service_mutation():
    provider = object.__new__(BaseProvider)
    provider.server = SimpleNamespace(
        error=lambda message, status: RuntimeError(f"{status}: {message}")
    )

    with pytest.raises(RuntimeError, match="503: Service Actions Not Available"):
        await provider.do_service_action("start", "synthetic.service")


def test_synthetic_file_listing_is_rooted_and_filters_non_gcode(tmp_path):
    gcode_root = tmp_path / "gcodes"
    gcode_root.mkdir()
    (gcode_root / "sample.gcode").write_text("G28\n", encoding="utf-8")
    (gcode_root / "notes.txt").write_text("not a print\n", encoding="utf-8")

    manager = object.__new__(FileManager)
    manager.file_paths = {"gcodes": str(gcode_root)}
    manager.check_reserved_path = lambda path, check_access, strict: False
    manager.get_path_info = lambda path, root: {"size": Path(path).stat().st_size}

    files = manager.get_file_list("gcodes", list_format=True)

    assert [entry["path"] for entry in files] == ["sample.gcode"]


def test_sqlite_record_codec_and_schema_stay_in_candidate_database(tmp_path):
    assert DATABASE_VERSION == 2
    db_path = tmp_path / SQL_DB_FILENAME
    with sqlite3.connect(db_path) as connection:
        connection.execute("CREATE TABLE fixture (value RECORD)")
        encoded = encode_record({"synthetic": "candidate-only"})
        connection.execute("INSERT INTO fixture(value) VALUES (?)", (encoded,))
        stored = connection.execute("SELECT value FROM fixture").fetchone()[0]

    assert decode_record(stored) == {"synthetic": "candidate-only"}
    assert db_path.parent == tmp_path

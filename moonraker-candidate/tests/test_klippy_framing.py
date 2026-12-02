"""Use anonymous Unix socket pairs so the fixture cannot reach a printer."""

import asyncio
import json
import socket
from types import SimpleNamespace

import pytest

from moonraker.components.klippy_connection import KlippyConnection


@pytest.mark.asyncio
async def test_macro_metadata_and_dispatch_over_synthetic_klippy_transport():
    connection = object.__new__(KlippyConnection)
    connection.closing = False
    connection.pending_requests = {}
    connection.remote_methods = {}
    scheduled = []
    connection.event_loop = SimpleNamespace(register_callback=lambda method, arg:
                                             scheduled.append(asyncio.create_task(method(arg))))
    events = []
    connection.server = SimpleNamespace(send_event=lambda *args: events.append(args))
    connection.writer = None

    async def close():
        if connection.writer:
            connection.writer.close()
            await connection.writer.wait_closed()
            connection.writer = None

    connection.close = close

    async def exchange(endpoint, arguments, result):
        frontend, synthetic = socket.socketpair()
        reader, connection.writer = await asyncio.open_connection(sock=frontend)
        fake_reader, fake_writer = await asyncio.open_connection(sock=synthetic)
        reader_task = asyncio.create_task(connection._read_stream(reader))
        web_request = SimpleNamespace(
            get_endpoint=lambda: endpoint, get_args=lambda: arguments,
            get_str=lambda key, default: arguments.get(key, default))
        request = asyncio.create_task(connection.request(web_request))
        try:
            frame = await asyncio.wait_for(fake_reader.readuntil(b"\x03"), 2)
            received = json.loads(frame[:-1])
            assert received["method"] == endpoint
            assert received["params"] == arguments
            fake_writer.write(json.dumps({"id": received["id"], "result": result}).encode()
                              + b"\x03")
            await fake_writer.drain()
            assert await asyncio.wait_for(request, 2) == result
            assert not connection.pending_requests
        finally:
            if not request.done():
                request.cancel()
            fake_writer.close()
            await fake_writer.wait_closed()
            await asyncio.wait_for(reader_task, 2)
            await asyncio.gather(request, *scheduled, return_exceptions=True)
            scheduled.clear()
        assert not connection.is_connected()

    await exchange("gcode/help", {}, {"_SYNTHETIC_MACRO": "Fixture description"})
    command = "_SYNTHETIC_MACRO ARG=fixture"
    await exchange("gcode/script", {"script": command}, "ok")
    assert events == [("klippy_connection:gcode_received", command)]

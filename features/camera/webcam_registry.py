#!/usr/bin/env python3
"""Manage exactly one Stock First camera entry through native Moonraker APIs.

This module never opens Moonraker's database files. It relies on the native
authorization decision for the loopback client and fails closed unless the
native ``/access/user`` route confirms the reserved trusted-system identity.
All other webcam entries remain untouched.
"""

import json
import re
import urllib.error
import urllib.parse
import urllib.request


MOONRAKER_BASE = "http://127.0.0.1:7125"
CAMERA_STREAM_URL = "/go2rtc/api/webrtc?src=k2plus"
CAMERA_SNAPSHOT_URL = "/go2rtc/api/frame.jpeg?src=k2plus"
OWNER_NAME = "Stock First Camera"
OWNER_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HOST_RE = re.compile(r"^[A-Za-z0-9.-]+$")
NATIVE_FIELDS = frozenset((
    "name", "location", "service", "target_fps", "stream_url",
    "snapshot_url", "flip_horizontal", "flip_vertical", "rotation"))


class WebcamRegistryError(RuntimeError):
    """The native webcam registry could not be changed safely."""


def camera_name(owner_id):
    """Return the reserved native name after validating local identity.

    Creality's installed Moonraker drops ``uid``, ``extra_data``, ``enabled``,
    and several upstream webcam fields from its public webcam representation.
    The reserved name plus the exact normalized entry in our root-owned
    registry is the available native identity. Preflight refuses any existing
    use of that name; removal also requires an exact match of every native
    field before issuing DELETE by name.
    """
    if not isinstance(owner_id, str) or not OWNER_ID_RE.fullmatch(owner_id):
        raise WebcamRegistryError("Camera ownership identity is invalid")
    return OWNER_NAME


def camera_entry(owner_id, host):
    """Create only fields supported and returned by native Creality Moonraker."""
    name = camera_name(owner_id)
    if (not isinstance(host, str) or len(host) > 253 or
            not HOST_RE.fullmatch(host) or host.startswith(".") or
            host.endswith(".") or ".." in host):
        raise WebcamRegistryError("Printer address is not a safe camera host")
    return {
        "name": name,
        "location": "printer",
        "service": "webrtc-go2rtc",
        "target_fps": 15,
        "stream_url": CAMERA_STREAM_URL,
        "snapshot_url": CAMERA_SNAPSHOT_URL,
        "flip_horizontal": False,
        "flip_vertical": False,
        "rotation": 0,
    }


def camera_entry_variants(owner_id, host):
    """Return exact current and historical rows for ownership verification."""
    current = camera_entry(owner_id, host)
    no_snapshot = dict(current)
    no_snapshot["snapshot_url"] = ""
    legacy = dict(current)
    legacy.update({
        "service": "iframe",
        "stream_url": "http://{}:4410/".format(host),
        "snapshot_url": "http://{}:4410/snapshot.jpg".format(host),
    })
    legacy_no_snapshot = dict(legacy)
    legacy_no_snapshot["snapshot_url"] = ""
    # A prior Mainsail port migration changed only the viewer's reserved iframe
    # endpoint from 4410 to 4409. Treat that exact same-host row as a known
    # legacy form so an authorized camera update can replace it safely.
    legacy_mainsail_port = dict(legacy)
    legacy_mainsail_port.update({
        "stream_url": "http://{}:4409/".format(host),
        "snapshot_url": "http://{}:4409/snapshot.jpg".format(host),
    })
    legacy_mainsail_no_snapshot = dict(legacy_mainsail_port)
    legacy_mainsail_no_snapshot["snapshot_url"] = ""
    # A previous Stock First candidate omitted `/api` from the stream URL.
    # That does not resolve to go2rtc's supported `/api/ws` signaling route
    # in either official frontend. Migrate only this exact owner row after
    # the installed ownership registry proves it was ours.
    legacy_missing_api_path = dict(current)
    legacy_missing_api_path["stream_url"] = "/go2rtc/webrtc?src=k2plus"
    return (current, no_snapshot, legacy, legacy_no_snapshot,
            legacy_mainsail_port, legacy_mainsail_no_snapshot,
            legacy_missing_api_path)


class MoonrakerWebcamRegistry:
    """Fail-closed, exact-record registration using Moonraker's public API."""

    def __init__(self, base_url=MOONRAKER_BASE, *, timeout=3.0,
                 opener=urllib.request.urlopen):
        parsed = urllib.parse.urlsplit(base_url)
        if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "::1") or
                parsed.port != 7125 or parsed.path not in ("", "/") or
                parsed.query or parsed.fragment or parsed.username or parsed.password):
            raise WebcamRegistryError("Moonraker registry endpoint must be loopback port 7125")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.opener = opener

    def _request(self, method, path, body=None):
        data = None if body is None else json.dumps(
            body, separators=(",", ":")).encode("utf-8")
        headers = {"Accept": "application/json", "Connection": "close"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self.base_url + path, data=data, headers=headers, method=method)
        try:
            response = self.opener(request, timeout=self.timeout)
            with response:
                status = response.getcode()
                raw = response.read(1024 * 1024 + 1)
        except (OSError, urllib.error.URLError, TimeoutError) as error:
            raise WebcamRegistryError("Native Moonraker webcam API is unavailable") from error
        if len(raw) > 1024 * 1024:
            raise WebcamRegistryError("Native Moonraker response exceeds its size limit")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeError, ValueError) as error:
            raise WebcamRegistryError("Native Moonraker returned invalid JSON") from error
        if status != 200 or not isinstance(payload, dict) or "error" in payload:
            raise WebcamRegistryError("Native Moonraker rejected the webcam operation")
        result = payload.get("result")
        if not isinstance(result, dict):
            raise WebcamRegistryError("Native Moonraker response has no result object")
        return result

    def _require_native_loopback_trust(self):
        # Creality's installed Moonraker predates the upstream `trusted`
        # boolean in /access/info. Its native /access/user route still returns
        # the reserved trusted-system identity for an authorized local client.
        result = self._request("GET", "/access/user")
        if result.get("username") != "_TRUSTED_USER_":
            raise WebcamRegistryError(
                "Native Moonraker does not authorize this local client")

    def _list(self):
        result = self._request("GET", "/server/webcams/list")
        records = result.get("webcams")
        if not isinstance(records, list) or any(not isinstance(item, dict)
                                                for item in records):
            raise WebcamRegistryError("Native Moonraker webcam list is invalid")
        return records

    def preflight_install(self, owner_id):
        """Verify native authorization and the reserved name before file publication.

        This is deliberately read-only. Installation must not publish camera
        files until the same native authorization path required for the later
        webcam-record transaction is known to work.
        """
        self._require_native_loopback_trust()
        records = self._list()
        expected_name = camera_name(owner_id)
        if any(item.get("name") == expected_name for item in records):
            raise WebcamRegistryError(
                "A camera already uses this installation name; preserving it for review")
        return len(records)

    @staticmethod
    def _matches_expected(record, expected):
        return (set(expected) == NATIVE_FIELDS and isinstance(record, dict) and
                set(record) == set(expected) | {"source"} and
                record.get("source") == "database" and
                all(record.get(key) == value for key, value in expected.items()))

    @staticmethod
    def _saved_entry_matches_owner(owner_id, expected):
        if not isinstance(expected, dict):
            return False
        try:
            stream = urllib.parse.urlsplit(expected.get("stream_url", ""))
            if stream.scheme or stream.netloc:
                host = stream.hostname
                if (stream.scheme != "http" or stream.port != 4410 or
                        stream.path != "/" or stream.query or stream.fragment or
                        stream.username or stream.password or
                        not isinstance(host, str) or not HOST_RE.fullmatch(host)):
                    return False
            else:
                host = "localhost"
                if (stream.path not in ("/go2rtc/api/webrtc",
                                        "/go2rtc/webrtc") or
                        stream.query != "src=k2plus" or stream.fragment or
                        stream.username or stream.password):
                    return False
            variants = camera_entry_variants(owner_id, host)
        except (ValueError, WebcamRegistryError):
            return False
        return expected in variants

    def ensure_present(self, owner_id, host, *, enabled=True,
                       expected_prior=None):
        """Add/reuse the exact owner row or migrate its exact snapshot-less form."""
        if type(enabled) is not bool:
            raise WebcamRegistryError("Camera enabled state is invalid")
        expected = camera_entry(owner_id, host)
        self._require_native_loopback_trust()
        current = self._list()
        named = [item for item in current if item.get("name") == expected["name"]]
        if named:
            if len(named) != 1:
                raise WebcamRegistryError("Owned camera record is duplicated or changed")
            actual = {key: named[0].get(key) for key in NATIVE_FIELDS}
            if actual == expected:
                return {"owner_id": owner_id, "name": expected["name"], "entry": expected}
            legacy_rows = camera_entry_variants(owner_id, host)[2:]
            registered_prior = (
                isinstance(expected_prior, dict) and
                expected_prior.get("owner_id") == owner_id and
                expected_prior.get("name") == expected["name"] and
                isinstance(expected_prior.get("entry"), dict) and
                expected_prior["entry"] in legacy_rows and
                any(self._matches_expected(named[0], variant)
                    for variant in legacy_rows))
            if not registered_prior:
                raise WebcamRegistryError("Owned camera record is changed")
            # Migrate only the exact old owned record. A failed POST leaves the
            # feature disabled with no webcam row; journal recovery removes any
            # exact row that was published before its response was lost.
            self._request("DELETE", "/server/webcams/item?" +
                          urllib.parse.urlencode({"name": expected["name"]}))
            if any(item.get("name") == expected["name"] for item in self._list()):
                raise WebcamRegistryError("Legacy camera row remains after migration delete")

        request_body = dict(expected)
        try:
            self._request("POST", "/server/webcams/item", request_body)
        except WebcamRegistryError:
            # A lost response can follow a committed native write. Reconcile
            # by listing and accepting only one exact native name/field match.
            pass
        current = self._list()
        named = [item for item in current if item.get("name") == expected["name"]]
        if len(named) != 1 or not self._matches_expected(named[0], expected):
            raise WebcamRegistryError("Native webcam registration was not verified")
        return {"owner_id": owner_id, "name": expected["name"], "entry": expected}

    def verify_owned(self, owner_id, saved_record):
        """Read-only verification of the exact registry-owned native row."""
        if (not isinstance(saved_record, dict) or
                set(saved_record) != {"owner_id", "name", "entry"} or
                saved_record.get("owner_id") != owner_id or
                not isinstance(saved_record.get("entry"), dict) or
                not self._saved_entry_matches_owner(owner_id, saved_record["entry"])):
            raise WebcamRegistryError("Saved camera ownership record is malformed")
        name = saved_record.get("name")
        if name != camera_name(owner_id) or saved_record["entry"].get("name") != name:
            raise WebcamRegistryError("Saved camera name does not match its owner identity")
        self._require_native_loopback_trust()
        records = self._list()
        matching = [item for item in records if item.get("name") == name]
        if len(matching) != 1 or not self._matches_expected(matching[0], saved_record["entry"]):
            raise WebcamRegistryError("Native camera ownership record failed verification")
        return True

    def remove_by_owner(self, owner_id, host):
        """Recover a record created before local ownership publication."""
        self._require_native_loopback_trust()
        records = self._list()
        variants = camera_entry_variants(owner_id, host)
        expected = variants[0]
        named = [item for item in records if item.get("name") == expected["name"]]
        if not named:
            return True
        if (len(named) != 1 or
                not any(self._matches_expected(named[0], variant)
                        for variant in variants)):
            raise WebcamRegistryError("Camera owner record is changed or ambiguous")
        actual = {key: named[0].get(key) for key in NATIVE_FIELDS}
        return self.remove_owned(owner_id, {
            "owner_id": owner_id, "name": expected["name"], "entry": actual})

    def remove_owned(self, owner_id, saved_record):
        """Delete only the same registered UID and unchanged owner-marked row."""
        if (not isinstance(saved_record, dict) or
                set(saved_record) != {"owner_id", "name", "entry"}):
            raise WebcamRegistryError("Saved camera ownership record is malformed")
        if saved_record.get("owner_id") != owner_id:
            raise WebcamRegistryError("Saved camera ownership identity does not match")
        name = saved_record.get("name")
        expected = saved_record.get("entry")
        if (not isinstance(owner_id, str) or not OWNER_ID_RE.fullmatch(owner_id) or
                name != camera_name(owner_id) or not isinstance(expected, dict) or
                expected.get("name") != name or
                not self._saved_entry_matches_owner(owner_id, expected)):
            raise WebcamRegistryError("Saved camera ownership identity does not match")
        self._require_native_loopback_trust()
        current = self._list()
        matches = [item for item in current if item.get("name") == name]
        if not matches:
            return True
        exact_match = len(matches) == 1 and self._matches_expected(matches[0], expected)
        legacy_migration_match = False
        if len(matches) == 1:
            stream = urllib.parse.urlsplit(expected.get("stream_url", ""))
            if stream.scheme == "http" and stream.hostname:
                legacy_rows = camera_entry_variants(owner_id, stream.hostname)[2:]
                legacy_migration_match = (
                    expected in legacy_rows and
                    any(self._matches_expected(matches[0], variant)
                        for variant in legacy_rows))
        if len(matches) != 1 or not (exact_match or legacy_migration_match):
            raise WebcamRegistryError("Camera record changed; preserving it for review")
        query = urllib.parse.urlencode({"name": name})
        self._request("DELETE", "/server/webcams/item?" + query)
        remaining = self._list()
        if any(item.get("name") == name for item in remaining):
            raise WebcamRegistryError("Native webcam record remains after removal")
        return True

    def remove_legacy_pending(self, owner_id, host):
        """Rollback an exact owned row recorded before registry publication."""
        camera_name(owner_id)
        return self.remove_by_owner(owner_id, host)

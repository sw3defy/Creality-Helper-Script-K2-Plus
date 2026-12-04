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
CAMERA_PORT = 4410
OWNER_NAME = "Stock First Camera"
OWNER_MARKER_KEY = "stock_first_camera"
OWNER_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
HOST_RE = re.compile(r"^[A-Za-z0-9.-]+$")


class WebcamRegistryError(RuntimeError):
    """The native webcam registry could not be changed safely."""


def camera_entry(owner_id, host, *, enabled=True):
    """Create the exact shared iframe entry for this installation identity."""
    if not isinstance(owner_id, str) or not OWNER_ID_RE.fullmatch(owner_id):
        raise WebcamRegistryError("Camera ownership identity is invalid")
    if (not isinstance(host, str) or len(host) > 253 or
            not HOST_RE.fullmatch(host) or host.startswith(".") or
            host.endswith(".") or ".." in host):
        raise WebcamRegistryError("Printer address is not a safe camera host")
    return {
        "name": OWNER_NAME,
        "location": "printer",
        "service": "iframe",
        "enabled": bool(enabled),
        "icon": "mdiWebcam",
        "target_fps": 15,
        "target_fps_idle": 5,
        "stream_url": "http://{}:{}/".format(host, CAMERA_PORT),
        "snapshot_url": "",
        "flip_horizontal": False,
        "flip_vertical": False,
        "rotation": 0,
        "aspect_ratio": "16:9",
        "extra_data": {OWNER_MARKER_KEY: {"schema": 1, "owner_id": owner_id}},
    }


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

    def preflight_install(self):
        """Verify native authorization and the reserved name before file publication.

        This is deliberately read-only. Installation must not publish camera
        files until the same native authorization path required for the later
        webcam-record transaction is known to work.
        """
        self._require_native_loopback_trust()
        records = self._list()
        if any(item.get("name") == OWNER_NAME for item in records):
            raise WebcamRegistryError(
                "A camera already uses the reserved name; preserving it for review")
        return len(records)

    @staticmethod
    def _owner_matches(record, owner_id):
        extra = record.get("extra_data")
        marker = extra.get(OWNER_MARKER_KEY) if isinstance(extra, dict) else None
        return isinstance(marker, dict) and marker == {
            "schema": 1, "owner_id": owner_id}

    @staticmethod
    def _matches_expected(record, expected):
        return (set(record) == set(expected) | {"source", "uid"} and
                record.get("source") == "database" and
                all(record.get(key) == value for key, value in expected.items()))

    @staticmethod
    def _matches_same_record_except_enabled(record, expected):
        if (set(record) != set(expected) | {"source", "uid"} or
                record.get("source") != "database" or
                type(record.get("enabled")) is not bool):
            return False
        return all(record.get(key) == value for key, value in expected.items()
                   if key != "enabled")

    @staticmethod
    def _saved_entry_matches_owner(owner_id, expected):
        if not isinstance(expected, dict):
            return False
        try:
            parsed = urllib.parse.urlsplit(expected.get("stream_url", ""))
            if (parsed.scheme != "http" or parsed.port != CAMERA_PORT or
                    parsed.path != "/" or parsed.query or parsed.fragment or
                    parsed.username or parsed.password or not parsed.hostname):
                return False
            if type(expected.get("enabled")) is not bool:
                return False
            canonical = camera_entry(
                owner_id, parsed.hostname, enabled=expected["enabled"])
        except (ValueError, WebcamRegistryError):
            return False
        return expected == canonical

    def ensure_present(self, owner_id, host, *, enabled=True):
        """Add one row or recognize the same exact owner row; never overwrite."""
        if type(enabled) is not bool:
            raise WebcamRegistryError("Camera enabled state is invalid")
        expected = camera_entry(owner_id, host, enabled=enabled)
        self._require_native_loopback_trust()
        current = self._list()
        owned = [item for item in current if self._owner_matches(item, owner_id)]
        if owned:
            if len(owned) != 1:
                raise WebcamRegistryError("Owned camera record is duplicated or changed")
            uid = owned[0].get("uid")
            if not isinstance(uid, str) or not uid:
                raise WebcamRegistryError("Owned camera record has no native UID")
            current_entry = dict(expected)
            state = owned[0].get("enabled")
            if type(state) is not bool:
                raise WebcamRegistryError("Owned camera enabled state is invalid")
            current_entry["enabled"] = state
            if not self._matches_expected(owned[0], current_entry):
                raise WebcamRegistryError("Owned camera record is duplicated or changed")
            saved = {"uid": uid, "entry": current_entry}
            return self.set_enabled(owner_id, saved, enabled)
        if any(item.get("name") == OWNER_NAME for item in current):
            raise WebcamRegistryError("A camera already uses the reserved name")

        request_body = dict(expected)
        try:
            result = self._request("POST", "/server/webcams/item", request_body)
            created = result.get("webcam")
        except WebcamRegistryError:
            # A lost response can follow a committed native write. Reconcile
            # through the read-only list and only adopt the unique exact marker.
            created = None
        if isinstance(created, dict) and self._matches_expected(created, expected):
            uid = created.get("uid")
            if isinstance(uid, str) and uid:
                return {"uid": uid, "entry": expected}
        current = self._list()
        owned = [item for item in current if self._owner_matches(item, owner_id)]
        if len(owned) != 1 or not self._matches_expected(owned[0], expected):
            raise WebcamRegistryError("Native webcam registration was not verified")
        uid = owned[0].get("uid")
        if not isinstance(uid, str) or not uid:
            raise WebcamRegistryError("Native webcam record has no verifiable UID")
        return {"uid": uid, "entry": expected}

    def set_enabled(self, owner_id, saved_record, enabled):
        """Change only the enabled bit of the exact registered record."""
        if type(enabled) is not bool:
            raise WebcamRegistryError("Camera enabled state is invalid")
        if (not isinstance(saved_record, dict) or
                set(saved_record) != {"uid", "entry"} or
                not isinstance(saved_record.get("entry"), dict)):
            raise WebcamRegistryError("Saved camera ownership record is malformed")
        current_entry = saved_record["entry"]
        if not self._saved_entry_matches_owner(owner_id, current_entry):
            raise WebcamRegistryError("Saved camera ownership identity does not match")
        uid = saved_record.get("uid")
        if not isinstance(uid, str) or not uid:
            raise WebcamRegistryError("Saved camera UID is invalid")
        self._require_native_loopback_trust()
        records = self._list()
        owned = [item for item in records if self._owner_matches(item, owner_id)]
        matching = [item for item in records if item.get("uid") == uid]
        if (len(owned) != 1 or len(matching) != 1 or owned[0] is not matching[0] or
                not self._matches_same_record_except_enabled(matching[0], current_entry)):
            raise WebcamRegistryError("Camera record changed; preserving it for review")
        updated_entry = dict(current_entry)
        updated_entry["enabled"] = enabled
        if current_entry["enabled"] != enabled:
            self._request("POST", "/server/webcams/item", {
                "uid": uid, "enabled": enabled})
        remaining = self._list()
        owned = [item for item in remaining if self._owner_matches(item, owner_id)]
        if (len(owned) != 1 or not self._matches_expected(owned[0], updated_entry) or
                owned[0].get("uid") != uid):
            raise WebcamRegistryError("Native camera enabled state was not verified")
        return {"uid": uid, "entry": updated_entry}

    def verify_owned(self, owner_id, saved_record):
        """Read-only verification of the exact native row and enabled state."""
        if (not isinstance(saved_record, dict) or
                set(saved_record) != {"uid", "entry"} or
                not isinstance(saved_record.get("entry"), dict) or
                not self._saved_entry_matches_owner(owner_id, saved_record["entry"])):
            raise WebcamRegistryError("Saved camera ownership record is malformed")
        uid = saved_record.get("uid")
        if not isinstance(uid, str) or not uid:
            raise WebcamRegistryError("Saved camera UID is invalid")
        self._require_native_loopback_trust()
        records = self._list()
        owned = [item for item in records if self._owner_matches(item, owner_id)]
        matching = [item for item in records if item.get("uid") == uid]
        if (len(owned) != 1 or len(matching) != 1 or owned[0] is not matching[0] or
                not self._matches_expected(matching[0], saved_record["entry"])):
            raise WebcamRegistryError("Native camera ownership record failed verification")
        return True

    def remove_by_owner(self, owner_id, host):
        """Recover a record created before its UID reached the local registry."""
        self._require_native_loopback_trust()
        records = self._list()
        owned = [item for item in records if self._owner_matches(item, owner_id)]
        if not owned:
            return True
        if len(owned) != 1 or type(owned[0].get("enabled")) is not bool:
            raise WebcamRegistryError("Camera owner record is changed or ambiguous")
        expected = camera_entry(owner_id, host, enabled=owned[0]["enabled"])
        if not self._matches_expected(owned[0], expected):
            raise WebcamRegistryError("Camera owner record is changed or ambiguous")
        uid = owned[0].get("uid")
        if not isinstance(uid, str) or not uid:
            raise WebcamRegistryError("Camera owner record has no verifiable UID")
        return self.remove_owned(owner_id, {"uid": uid, "entry": expected})

    def remove_owned(self, owner_id, saved_record):
        """Delete only the same registered UID and unchanged owner-marked row."""
        if not isinstance(saved_record, dict) or set(saved_record) != {"uid", "entry"}:
            raise WebcamRegistryError("Saved camera ownership record is malformed")
        uid = saved_record.get("uid")
        expected = saved_record.get("entry")
        extra = expected.get("extra_data") if isinstance(expected, dict) else None
        marker = extra.get(OWNER_MARKER_KEY) if isinstance(extra, dict) else None
        if (not isinstance(owner_id, str) or not OWNER_ID_RE.fullmatch(owner_id) or
                not isinstance(uid, str) or not uid or not isinstance(expected, dict) or
                marker != {"schema": 1, "owner_id": owner_id} or
                not self._saved_entry_matches_owner(owner_id, expected)):
            raise WebcamRegistryError("Saved camera ownership identity does not match")
        self._require_native_loopback_trust()
        current = self._list()
        owner_records = [item for item in current
                         if self._owner_matches(item, owner_id)]
        if len(owner_records) > 1:
            raise WebcamRegistryError("Duplicate camera ownership markers; preserving all records")
        matches = [item for item in current if item.get("uid") == uid]
        if not matches:
            if owner_records:
                raise WebcamRegistryError("Camera ownership marker remains under another UID")
            return True
        if (len(matches) != 1 or not self._owner_matches(matches[0], owner_id) or
                len(owner_records) != 1 or owner_records[0] is not matches[0] or
                not self._matches_same_record_except_enabled(matches[0], expected)):
            raise WebcamRegistryError("Camera record changed; preserving it for review")
        query = urllib.parse.urlencode({"uid": uid})
        self._request("DELETE", "/server/webcams/item?" + query)
        remaining = self._list()
        if any(item.get("uid") == uid or self._owner_matches(item, owner_id)
               for item in remaining):
            raise WebcamRegistryError("Native webcam record remains after removal")
        return True

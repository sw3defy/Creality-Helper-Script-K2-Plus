"""Fail-closed, reversible patch for the native Fluidd camera routes.

This module transforms configuration bytes only. The caller must provide the
transaction journal, preserved file metadata, nginx validation/reload, and
independent recovery required before physical use.
"""

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile


BEGIN = "# BEGIN STOCK-FIRST CAMERA ROUTES v1"
END = "# END STOCK-FIRST CAMERA ROUTES v1"

ROUTE_BLOCK = """# BEGIN STOCK-FIRST CAMERA ROUTES v1
    location ^~ /go2rtc/ {
        proxy_pass http://127.0.0.1:4410;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection \"upgrade\";
        proxy_set_header Host $http_host;
        proxy_set_header Origin $http_origin;
        proxy_set_header Cookie $http_cookie;
        proxy_set_header X-StockFirst-Client-IP $remote_addr;
        proxy_buffering off;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
    location = /__stock_first__/camera-session {
        proxy_pass http://127.0.0.1:4410/__stock_first__/camera-session;
        proxy_http_version 1.1;
        proxy_set_header Connection \"\";
        proxy_set_header Upgrade \"\";
        proxy_set_header Host $http_host;
        proxy_set_header Origin $http_origin;
        proxy_set_header Cookie $http_cookie;
        proxy_set_header X-StockFirst-Client-IP $remote_addr;
        proxy_read_timeout 15s;
        proxy_send_timeout 15s;
    }
# END STOCK-FIRST CAMERA ROUTES v1"""


class NginxRouteError(RuntimeError):
    """The native config is not an unambiguous supported shape."""


NGINX_CONFIG_PATH = "/etc/nginx/nginx.conf"
NGINX_ROUTE_JOURNAL = "/mnt/UDISK/.stock-first-camera-nginx-transaction.json"
MAX_CONFIG_BYTES = 2 * 1024 * 1024


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def make_receipt(config, *, path=NGINX_CONFIG_PATH, mode=0o644, uid=0, gid=0,
                 atime_ns=0, mtime_ns=0, xattrs=None):
    """Describe the exact native file and its one permitted routed form."""
    if path != NGINX_CONFIG_PATH or not isinstance(config, bytes) or len(config) > MAX_CONFIG_BYTES:
        raise NginxRouteError("native nginx path or configuration size is not approved")
    routed = install_route(config)
    return {
        "schema": 1,
        "path": path,
        "original_b64": base64.b64encode(config).decode("ascii"),
        "original_sha256": sha256(config),
        "routed_sha256": sha256(routed),
        "mode": int(mode), "uid": int(uid), "gid": int(gid),
        "atime_ns": int(atime_ns), "mtime_ns": int(mtime_ns),
        "xattrs": list(xattrs or []),
    }


def _validate_config_parent(path):
    parent = os.path.dirname(os.path.abspath(path))
    try:
        info = os.lstat(parent)
    except OSError as error:
        raise NginxRouteError("native nginx configuration directory is unavailable") from error
    if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode) or
            info.st_uid != 0 or info.st_gid != 0 or
            stat.S_IMODE(info.st_mode) & 0o022):
        raise NginxRouteError("native nginx configuration directory is unsafe")


def receipt_original(receipt, *, expected_path=NGINX_CONFIG_PATH):
    keys = {"schema", "path", "original_b64", "original_sha256", "routed_sha256",
            "mode", "uid", "gid", "atime_ns", "mtime_ns", "xattrs"}
    if (not isinstance(receipt, dict) or set(receipt) != keys or
            type(receipt.get("schema")) is not int or receipt["schema"] != 1 or
            receipt.get("path") != expected_path or
            type(receipt.get("mode")) is not int or receipt["mode"] & ~0o777 or
            type(receipt.get("uid")) is not int or receipt["uid"] < 0 or
            type(receipt.get("gid")) is not int or receipt["gid"] < 0 or
            any(type(receipt.get(key)) is not int or receipt[key] < 0
                for key in ("atime_ns", "mtime_ns")) or
            not isinstance(receipt.get("xattrs"), list)):
        raise NginxRouteError("nginx ownership receipt is malformed")
    seen_xattrs = set()
    for item in receipt["xattrs"]:
        if (not isinstance(item, list) or len(item) != 2 or
                not isinstance(item[0], str) or not item[0] or item[0] in seen_xattrs):
            raise NginxRouteError("nginx extended-attribute receipt is malformed")
        seen_xattrs.add(item[0])
        try:
            base64.b64decode(item[1], validate=True)
        except (ValueError, TypeError) as error:
            raise NginxRouteError("nginx extended-attribute value is malformed") from error
    try:
        original = base64.b64decode(receipt["original_b64"], validate=True)
    except (ValueError, TypeError) as error:
        raise NginxRouteError("nginx original-state backup is malformed") from error
    if (len(original) > MAX_CONFIG_BYTES or sha256(original) != receipt["original_sha256"] or
            sha256(install_route(original)) != receipt["routed_sha256"]):
        raise NginxRouteError("nginx original-state backup does not match the receipt")
    return original


def read_receipt(path=NGINX_CONFIG_PATH):
    _validate_config_parent(path)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise NginxRouteError("native nginx configuration must be a regular, singly linked file")
    if info.st_size > MAX_CONFIG_BYTES:
        raise NginxRouteError("native nginx configuration exceeds the approved size limit")
    with open(path, "rb") as stream:
        original = stream.read(MAX_CONFIG_BYTES + 1)
    if len(original) > MAX_CONFIG_BYTES:
        raise NginxRouteError("native nginx configuration exceeds the approved size limit")
    if not all(hasattr(os, name) for name in ("listxattr", "getxattr", "setxattr")):
        raise NginxRouteError("the runtime cannot preserve nginx extended attributes")
    try:
        xattrs = [[name, base64.b64encode(os.getxattr(path, name)).decode("ascii")]
                  for name in sorted(os.listxattr(path))]
    except OSError as error:
        raise NginxRouteError("nginx extended attributes cannot be captured safely") from error
    return make_receipt(
        original, path=path, mode=stat.S_IMODE(info.st_mode), uid=info.st_uid,
        gid=info.st_gid, atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns,
        xattrs=xattrs)


def _atomic_replace(path, data, receipt, *, restore_metadata=False):
    _validate_config_parent(path)
    directory = os.path.dirname(path)
    fd, temporary = tempfile.mkstemp(prefix=".stock-first-nginx-", dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chown(temporary, receipt["uid"], receipt["gid"])
        os.chmod(temporary, receipt["mode"])
        for name, value in receipt["xattrs"]:
            os.setxattr(temporary, name, base64.b64decode(value))
        if restore_metadata:
            os.utime(temporary, ns=(receipt["atime_ns"], receipt["mtime_ns"]))
        os.replace(temporary, path)
        directory_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def _validate_live(path, receipt):
    _validate_config_parent(path)
    info = os.lstat(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise NginxRouteError("native nginx configuration type changed")
    with open(path, "rb") as stream:
        current = stream.read(MAX_CONFIG_BYTES + 1)
    if (info.st_uid != receipt["uid"] or info.st_gid != receipt["gid"] or
            stat.S_IMODE(info.st_mode) != receipt["mode"]):
        raise NginxRouteError("native nginx configuration ownership or permissions changed")
    try:
        current_xattrs = [[name, base64.b64encode(os.getxattr(path, name)).decode("ascii")]
                          for name in sorted(os.listxattr(path))]
    except (AttributeError, OSError) as error:
        raise NginxRouteError("native nginx extended attributes cannot be verified") from error
    if current_xattrs != receipt["xattrs"]:
        raise NginxRouteError("native nginx extended attributes changed")
    digest = sha256(current)
    if digest == receipt["original_sha256"]:
        return current, "original"
    try:
        without_route = remove_route(current)
        routed = install_route(without_route)
    except NginxRouteError:
        raise NginxRouteError("native nginx differs outside an exact registered camera route")
    if routed != current:
        raise NginxRouteError("native nginx camera route is not in its exact registered position")
    return current, "routed"


def restore_original_timestamps(receipt, *, path=NGINX_CONFIG_PATH):
    """Restore captured access/modify times only when exact original bytes are live."""
    original = receipt_original(receipt, expected_path=path)
    current, state = _validate_live(path, receipt)
    if state != "original" or current != original:
        raise NginxRouteError("cannot restore timestamps on a non-original nginx configuration")
    os.utime(path, ns=(receipt["atime_ns"], receipt["mtime_ns"]))
    info = os.stat(path)
    if (info.st_atime_ns != receipt["atime_ns"] or
            info.st_mtime_ns != receipt["mtime_ns"]):
        raise NginxRouteError("original nginx timestamps could not be restored")
    return True


def _write_journal(receipt, operation, journal_path):
    document = {"schema": 1, "operation": operation, "phase": "prepared",
                "receipt": receipt}
    directory = os.path.dirname(os.path.abspath(journal_path))
    try:
        directory_info = os.lstat(directory)
    except OSError as error:
        raise NginxRouteError("the protected nginx journal directory is unavailable") from error
    if (not stat.S_ISDIR(directory_info.st_mode) or stat.S_ISLNK(directory_info.st_mode) or
            directory_info.st_uid != 0 or directory_info.st_gid != 0 or
            stat.S_IMODE(directory_info.st_mode) & 0o022):
        raise NginxRouteError("the protected nginx journal directory is unsafe")
    if os.path.lexists(journal_path):
        raise NginxRouteError("a camera nginx transaction is already pending")
    fd, temporary = tempfile.mkstemp(prefix=".stock-first-camera-nginx-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="ascii") as stream:
            json.dump(document, stream, sort_keys=True, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        if hasattr(os, "chown"):
            os.chown(temporary, 0, 0)
        os.chmod(temporary, 0o600)
        os.replace(temporary, journal_path)
        parent_fd = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    finally:
        if os.path.lexists(temporary):
            os.unlink(temporary)


def _command(runner, command):
    result = runner(command)
    code = getattr(result, "returncode", result if isinstance(result, int) else 0)
    if code != 0:
        raise NginxRouteError("nginx validation or reload failed ({})".format(code))


def _default_runner(command):
    return subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=False)


def check_nginx(runner=_default_runner):
    """Require the current native config to parse before preparing a route receipt."""
    _command(runner, ("nginx", "-t"))
    return True


def _remove_journal(path):
    if os.path.lexists(path):
        directory_info = os.lstat(os.path.dirname(os.path.abspath(path)))
        if (not stat.S_ISDIR(directory_info.st_mode) or
                directory_info.st_uid != 0 or directory_info.st_gid != 0 or
                stat.S_IMODE(directory_info.st_mode) & 0o022):
            raise NginxRouteError("nginx recovery journal directory is unsafe")
        info = os.lstat(path)
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
                stat.S_IMODE(info.st_mode) != 0o600 or info.st_uid != 0 or info.st_gid != 0):
            raise NginxRouteError("nginx recovery journal is not a regular file")
        os.unlink(path)
        parent = os.open(os.path.dirname(path), os.O_RDONLY)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)


def enable_route(receipt, *, path=NGINX_CONFIG_PATH, journal_path=NGINX_ROUTE_JOURNAL,
                 runner=_default_runner, fault_hook=None):
    original = receipt_original(receipt, expected_path=path)
    if path != receipt["path"]:
        raise NginxRouteError("nginx route path differs from the exact ownership receipt")
    current, state = _validate_live(path, receipt)
    if state == "routed":
        _command(runner, ("nginx", "-t"))
        return False
    routed = install_route(original)
    _write_journal(receipt, "enable", journal_path)
    try:
        _atomic_replace(path, routed, receipt)
        if fault_hook:
            fault_hook("published")
        _command(runner, ("nginx", "-t"))
        _command(runner, ("/etc/init.d/nginx", "reload"))
        _remove_journal(journal_path)
        return True
    except BaseException:
        _live, live_state = _validate_live(path, receipt)
        if live_state == "routed":
            _atomic_replace(path, original, receipt, restore_metadata=True)
            _command(runner, ("nginx", "-t"))
            _command(runner, ("/etc/init.d/nginx", "reload"))
        _remove_journal(journal_path)
        raise


def disable_route(receipt, *, path=NGINX_CONFIG_PATH, journal_path=NGINX_ROUTE_JOURNAL,
                  runner=_default_runner, fault_hook=None):
    original = receipt_original(receipt, expected_path=path)
    if path != receipt["path"]:
        raise NginxRouteError("nginx route path differs from the exact ownership receipt")
    current, state = _validate_live(path, receipt)
    if state == "original":
        _command(runner, ("nginx", "-t"))
        restore_original_timestamps(receipt, path=path)
        return False
    restored = remove_route(current)
    _write_journal(receipt, "disable", journal_path)
    try:
        _atomic_replace(path, restored, receipt, restore_metadata=(restored == original))
        if fault_hook:
            fault_hook("published")
        _command(runner, ("nginx", "-t"))
        _command(runner, ("/etc/init.d/nginx", "reload"))
        if restored == original:
            restore_original_timestamps(receipt, path=path)
        _remove_journal(journal_path)
        return True
    except BaseException:
        live, live_state = _validate_live(path, receipt)
        if live_state == "original":
            _atomic_replace(path, install_route(restored), receipt)
            _command(runner, ("nginx", "-t"))
            _command(runner, ("/etc/init.d/nginx", "reload"))
        _remove_journal(journal_path)
        raise


def recover_route_journal(*, path=NGINX_CONFIG_PATH, journal_path=NGINX_ROUTE_JOURNAL,
                          runner=_default_runner, post_verify=None):
    """Finish the journaled route intent without guessing from partial state."""
    if not os.path.lexists(journal_path):
        return False
    directory_info = os.lstat(os.path.dirname(os.path.abspath(journal_path)))
    if (not stat.S_ISDIR(directory_info.st_mode) or
            directory_info.st_uid != 0 or directory_info.st_gid != 0 or
            stat.S_IMODE(directory_info.st_mode) & 0o022):
        raise NginxRouteError("nginx recovery journal directory is unsafe")
    info = os.lstat(journal_path)
    if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or
            stat.S_IMODE(info.st_mode) != 0o600 or info.st_uid != 0 or info.st_gid != 0):
        raise NginxRouteError("nginx recovery journal metadata is unsafe")
    with open(journal_path, encoding="ascii") as stream:
        journal = json.load(stream)
    if (not isinstance(journal, dict) or set(journal) != {"schema", "operation", "phase", "receipt"} or
            journal.get("schema") != 1 or journal.get("operation") not in ("enable", "disable") or
            journal.get("phase") != "prepared"):
        raise NginxRouteError("nginx recovery journal is malformed")
    receipt = journal["receipt"]
    original = receipt_original(receipt, expected_path=path)
    current, state = _validate_live(path, receipt)
    if journal["operation"] == "enable":
        if state == "original":
            _atomic_replace(path, install_route(original), receipt)
        # A crash can happen after publication but before validation/reload.
        _command(runner, ("nginx", "-t"))
        _command(runner, ("/etc/init.d/nginx", "reload"))
    else:
        if state == "routed":
            restored = remove_route(current)
            _atomic_replace(path, restored, receipt, restore_metadata=(restored == original))
        # The file may already be restored while nginx still has the old
        # in-memory configuration from an interrupted disable.
        _command(runner, ("nginx", "-t"))
        _command(runner, ("/etc/init.d/nginx", "reload"))
    if post_verify is not None and post_verify() is not True:
        raise NginxRouteError("nginx recovery post-verification did not pass")
    if journal["operation"] == "disable":
        restored, state = _validate_live(path, receipt)
        if state == "original" and restored == original:
            restore_original_timestamps(receipt, path=path)
    _remove_journal(journal_path)
    return True


def _scan(text):
    """Yield syntax characters outside comments and quoted strings."""
    quote = None
    escaped = False
    comment = False
    for index, char in enumerate(text):
        if comment:
            if char == "\n":
                comment = False
            continue
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char == "#":
            comment = True
        elif char in ("'", '"'):
            quote = char
        elif char in "{};":
            yield index, char
    if quote:
        raise NginxRouteError("nginx configuration has an unterminated quoted string")


def _server_blocks(text):
    """Return direct http-context server blocks with their source offsets."""
    events = list(_scan(text))
    stack = []
    blocks = []
    event_by_index = {index: char for index, char in events}
    for index, char in events:
        if char == "{":
            prefix = text[:index]
            depth = len(stack)
            # The printer's HTTP server blocks are direct children of `http`.
            if depth == 1 and re.search(r"\bserver\s*$", prefix.rstrip()):
                start = index
                stack.append((index, start))
            else:
                stack.append((index, None))
        elif char == "}":
            if not stack:
                raise NginxRouteError("nginx configuration has unbalanced braces")
            start_index, server_start = stack.pop()
            if server_start is not None:
                blocks.append((start_index, index, text[start_index + 1:index]))
    if stack:
        raise NginxRouteError("nginx configuration has unbalanced braces")
    del event_by_index
    return blocks


def _directives(body):
    """Return semicolon-terminated directives at the server's direct level."""
    result = []
    depth = 0
    start = 0
    quote = None
    escaped = False
    comment = False
    for index, char in enumerate(body):
        if comment:
            if char == "\n":
                comment = False
            continue
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char == "#":
            comment = True
        elif char in ("'", '"'):
            quote = char
        elif char == "{":
            depth += 1
            if depth == 1:
                start = index + 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                raise NginxRouteError("nginx server block is malformed")
        elif char == ";" and depth == 0:
            statement = re.sub(r"(?m)#.*$", "", body[start:index]).strip()
            if statement:
                result.append(statement)
            start = index + 1
    if depth != 0 or quote:
        raise NginxRouteError("nginx server block is malformed")
    return result


def _listens_on_4408(body):
    for directive in _directives(body):
        parts = directive.split()
        if not parts or parts[0] != "listen":
            continue
        address = parts[1] if len(parts) > 1 else ""
        if address == "4408" or address.endswith(":4408"):
            return True
    return False


def _target(text):
    blocks = _server_blocks(text)
    matches = [(start, end, body) for start, end, body in blocks
               if _listens_on_4408(body)]
    if len(matches) != 1:
        raise NginxRouteError("expected exactly one native HTTP server listening on port 4408")
    return matches[0]


def _render(indent, newline):
    return newline.join(indent + line if line else line
                        for line in ROUTE_BLOCK.split("\n"))


def install_route(config):
    """Add the exact fixed-camera proxy inside the unique 4408 server block."""
    if not isinstance(config, bytes):
        raise TypeError("nginx configuration must be bytes")
    try:
        text = config.decode("utf-8")
    except UnicodeError as error:
        raise NginxRouteError("nginx configuration is not valid UTF-8") from error
    start, end, body = _target(text)
    marker_count = text.count(BEGIN)
    if marker_count:
        marker_pos = text.index(BEGIN)
        line_start = text.rfind("\n", 0, marker_pos) + 1
        indent = text[line_start:marker_pos]
        newline = "\r\n" if "\r\n" in text else "\n"
        if (marker_count == 1 and text.count(END) == 1 and
                text.startswith(_render(indent, newline), line_start)):
            return config
        raise NginxRouteError("an unknown or partial camera route marker already exists")
    if "go2rtc" in body or "/__stock_first__/camera-session" in body:
        raise NginxRouteError("an unexpected camera route already exists in the 4408 server")
    indent_match = re.search(r"(?m)^([ \t]*)location\s+/webcam/(?:\s|$)", body)
    if indent_match is None:
        raise NginxRouteError("native 4408 server has no verified webcam location anchor")
    indent = indent_match.group(1)
    newline = "\r\n" if "\r\n" in text else "\n"
    block = _render(indent, newline)
    insertion = end
    # Keep the existing server close brace and all original bytes otherwise.
    return (text[:insertion] + newline + block + newline + text[insertion:]).encode("utf-8")


def remove_route(config):
    """Remove only the byte-identical managed route from the unique 4408 server."""
    if not isinstance(config, bytes):
        raise TypeError("nginx configuration must be bytes")
    try:
        text = config.decode("utf-8")
    except UnicodeError as error:
        raise NginxRouteError("nginx configuration is not valid UTF-8") from error
    _target(text)
    if not text.count(BEGIN) and not text.count(END):
        return config
    newline = "\r\n" if "\r\n" in text else "\n"
    marker_pos = text.index(BEGIN)
    line_start = text.rfind("\n", 0, marker_pos) + 1
    indent = text[line_start:marker_pos]
    exact = _render(indent, newline)
    if (text.count(BEGIN) != 1 or text.count(END) != 1 or
            text.count(exact) != 1 or not text.startswith(exact, line_start)):
        raise NginxRouteError("camera route differs from the exact registered block")
    start = line_start
    if start == 0 or text[start - 1] != "\n":
        raise NginxRouteError("camera route placement is not canonical")
    prefix_start = start - 1
    if newline == "\r\n":
        prefix_start -= 1
    end = start + len(exact)
    suffix_end = end
    if text[suffix_end:suffix_end + len(newline)] == newline:
        suffix_end += len(newline)
    restored = text[:prefix_start] + text[suffix_end:]
    _target(restored)
    if BEGIN in restored or END in restored:
        raise NginxRouteError("camera route marker remained after removal")
    return restored.encode("utf-8")

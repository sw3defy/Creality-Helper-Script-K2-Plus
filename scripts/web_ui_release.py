#!/usr/bin/env python3
"""Safely stage and install approved web UI releases.

Usage: python3 scripts/web_ui_release.py fluidd|mainsail

Fluidd uses UDISK storage and atomic directory transactions.
Initial Fluidd migration may reload nginx after validation.
Existing camera customizations are preserved.
Moonraker and Klipper are not restarted.
"""
import json
import re
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
import urllib.request
import zipfile

PROJECTS = {
    "fluidd": ("fluidd-core/fluidd", "fluidd.zip"),
    "mainsail": ("mainsail-crew/mainsail", "mainsail.zip"),
}
MAX_ZIP = 80 * 1024 * 1024
MAX_UNPACKED = 200 * 1024 * 1024

def get_json(url):
    request = urllib.request.Request(url, headers={
        "User-Agent": "K2Plus-Helper-Release-Installer",
        "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)

# Camera customizations are maintained by the existing camera installer.
# Preserve its exact script, not a guessed replacement. Reject ambiguous cases.
CAMERA_FUNCTIONS = ("enableCamera", "enableMainsailCams")
CAMERA_BLOCK = re.compile(r"<script\b[^>]*>[\s\S]*?</script\s*>", re.I)

def extract_camera_scripts(index_path):
    if index_path.is_symlink():
        raise RuntimeError("Refusing symlinked web UI index")
    if not index_path.is_file():
        return []
    content = index_path.read_text(encoding="utf-8", errors="replace")
    scripts = []
    for block in CAMERA_BLOCK.findall(content):
        if any(re.search(r"\bfunction\s+" + name + r"\s*\(", block)
               for name in CAMERA_FUNCTIONS):
            scripts.append(block)
    for name in CAMERA_FUNCTIONS:
        if re.search(r"\bfunction\s+" + name + r"\s*\(", content) and not any(
            re.search(r"\bfunction\s+" + name + r"\s*\(", block) for block in scripts
        ):
            raise RuntimeError("Cannot isolate camera customization: " + name)
    if len(scripts) > 1:
        raise RuntimeError("Multiple camera scripts require manual review")
    # A partially installed or mixed-generation camera injection is not safe
    # to transplant automatically: retain the working UI for manual review.
    if "go2rtc_keepalive" in content or "var cameraReady" in content:
        frames = re.findall(r"<iframe\b[^>]*>[\s\S]*?</iframe\s*>", content, re.I)
        frames = [f for f in frames if re.search(r'\bid="go2rtc_keepalive"', f)]
        if len(frames) != 1 or len(scripts) != 1:
            raise RuntimeError("Ambiguous legacy camera integration")
        if not all(t in scripts[0] for t in ("var cameraReady", "function enableCamera", "function checkAndReload", "/go2rtc/api/streams")):
            raise RuntimeError("Unknown legacy camera integration")
        combined = frames[0] + scripts[0]
        if content.count(combined) != 1:
            raise RuntimeError("Legacy camera block is not contiguous")
        return [combined]
    if len(scripts) == 1:
        script = scripts[0]
        for name in CAMERA_FUNCTIONS:
            if len(re.findall(r"\bfunction\s+" + name + r"\s*\(", content)) > 1:
                raise RuntimeError("Duplicate camera function requires manual review")
        if not any(re.search(r"\bfunction\s+" + name + r"\s*\(", script)
                   for name in CAMERA_FUNCTIONS):
            raise RuntimeError("Camera script cannot be isolated")
    return scripts

def has_camera_customization(index_path):
    return bool(extract_camera_scripts(index_path))

def preserve_camera_scripts(source_index, staged_index):
    scripts = extract_camera_scripts(source_index)
    if not scripts:
        return False
    if staged_index.is_symlink() or not staged_index.is_file():
        raise RuntimeError("Missing or symlinked staged UI index")
    content = staged_index.read_text(encoding="utf-8")
    if any(re.search(r"\bfunction\s+" + name + r"\s*\(", content)
           for name in CAMERA_FUNCTIONS):
        raise RuntimeError("Staged UI already has camera customization; manual review required")
    if content.lower().count("</body>") != 1:
        raise RuntimeError("Staged UI has no unique closing body tag")
    content = re.sub(r"</body>", lambda match: "\n".join(scripts) + "\n" + match.group(),
                     content, count=1, flags=re.I)
    staged_index.write_text(content, encoding="utf-8")
    return True

def validate_release_archive(archive):
    """Reject unsafe ZIP members before extraction to a disposable directory."""
    with zipfile.ZipFile(str(archive)) as z:
        members = z.infolist()
        total = 0
        seen = set()
        files = set()
        directories = set()
        if len(members) > 20000:
            raise RuntimeError("Release contains too many entries")
        for member in members:
            raw = member.filename
            path = Path(raw)
            mode = member.external_attr >> 16
            kind = stat.S_IFMT(mode)
            parts = path.parts
            if (not raw or "\x00" in raw or "\\" in raw or
                path.is_absolute() or ".." in parts or
                any(part in ("", ".") for part in parts) or
                stat.S_ISLNK(mode) or
                kind not in (0, stat.S_IFREG, stat.S_IFDIR)):
                raise RuntimeError("Unsafe release archive entry")
            canonical = raw.rstrip("/")
            if canonical in seen:
                raise RuntimeError("Duplicate release archive entry")
            seen.add(canonical)
            is_dir = member.is_dir()
            if is_dir and kind == stat.S_IFREG:
                raise RuntimeError("Directory entry declared as regular file")
            if not is_dir and kind == stat.S_IFDIR:
                raise RuntimeError("File entry declared as directory")
            if is_dir:
                directories.add(canonical)
            else:
                files.add(canonical)
            total += member.file_size
            if total > MAX_UNPACKED:
                raise RuntimeError("Expanded release exceeds size limit")
        for path in files | directories:
            parents = Path(path).parents
            if any(str(parent) in files for parent in parents if str(parent) != "."):
                raise RuntimeError("Archive file conflicts with nested path")
        if "index.html" not in files:
            raise RuntimeError("Release missing regular index.html")
        return members


def promote_staged_ui(stage, target, backup):
    """Promote prepared UI; retain or restore original on failure."""
    if backup.exists() or backup.is_symlink():
        raise RuntimeError("Previous rollback backup exists: " + str(backup))
    if target.is_symlink() or stage.is_symlink():
        raise RuntimeError("Refusing symlinked UI directory")
    swapped = False
    if target.exists():
        target.rename(backup)
        swapped = True
    try:
        stage.rename(target)
    except Exception as install_error:
        if swapped:
            try:
                backup.rename(target)
            except Exception as rollback_error:
                raise RuntimeError(
                    "UI promotion AND automatic rollback failed. Original UI at {}. "
                    "Install error: {}. Rollback error: {}".format(
                        backup, install_error, rollback_error)
                ) from install_error
        raise
    return swapped


def require_idle():
    base = "http://127.0.0.1:7125"
    info = get_json(base + "/server/info")["result"]
    if not info["klippy_connected"] or info["klippy_state"] != "ready" or info["failed_components"] or "update_manager" in info["components"]:
        raise RuntimeError("Printer health or core update protection check failed")
    state = get_json(base + "/printer/objects/query?print_stats")["result"]["status"]["print_stats"]["state"]
    queue = get_json(base + "/server/job_queue/status")["result"]
    if state not in ("standby", "complete", "cancelled") or queue["queued_jobs"]:
        raise RuntimeError("Printer must be idle with an empty queue")

def verify_http(name, target):
    require_idle()
    port = {"fluidd": 4408, "mainsail": 4409}[name]
    base = "http://127.0.0.1:{}".format(port)
    with urllib.request.urlopen(base + "/", timeout=15) as response:
        if response.read() != (target / "index.html").read_bytes():
            raise RuntimeError("Served index does not match installed index")
    if name == "fluidd":
        config = Path("/etc/nginx/nginx.conf").read_text()
        camera_configured = (
            has_camera_customization(target / "index.html")
            or "/go2rtc/" in config
        )
        if not camera_configured:
            print("Camera support not configured; snapshot check skipped")
            return
    with urllib.request.urlopen(base + "/go2rtc/api/frame.jpeg?src=k2plus", timeout=20) as response:
        if response.read(2) != b"\xff\xd8":
            raise RuntimeError("Camera snapshot is not JPEG")


def fluidd_manifest(root):
    import hashlib

    if not root.is_dir() or root.is_symlink():
        raise RuntimeError("Invalid Fluidd directory")

    result = {}

    for path in sorted(root.rglob("*")):
        relative = str(path.relative_to(root))

        if path.is_symlink():
            raise RuntimeError("Unexpected symlink: " + str(path))

        if path.is_dir():
            result[relative] = ("directory", "")
        elif path.is_file():
            digest = hashlib.sha256()

            with path.open("rb") as stream:
                while True:
                    block = stream.read(1024 * 1024)
                    if not block:
                        break
                    digest.update(block)

            result[relative] = ("file", digest.hexdigest())
        else:
            raise RuntimeError("Unsupported filesystem entry")

    if "index.html" not in result:
        raise RuntimeError("Fluidd index missing")

    return result


def fluidd_root_location(config):
    import re

    # Tokenize nginx syntax while preserving byte offsets.
    # Comments and quoted strings cannot create false blocks.
    pattern = re.compile(
        rb"""#[^\r\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{};]|(?:\\.|[^\s{};#"'\\])+"""
    )

    stack = []
    directive = []
    servers = []

    for match in pattern.finditer(config):
        token = match.group()

        if token.startswith(b"#"):
            continue

        if token == b"{":
            name = directive[0].group() if directive else b""

            frame = {
                "name": name,
                "listen": [],
                "roots": [],
                "includes": []
            }

            if (
                name == b"server"
                and len(stack) == 1
                and stack[-1]["name"] == b"http"
            ):
                servers.append(frame)

            stack.append(frame)
            directive = []

        elif token == b"}":
            if not stack or directive:
                raise RuntimeError("Invalid nginx block structure")

            stack.pop()
            directive = []

        elif token == b";":
            if stack and directive:
                frame = stack[-1]
                name = directive[0].group()

                if name == b"listen":
                    frame["listen"].append(
                        [item.group() for item in directive[1:]]
                    )

                elif name == b"root":
                    frame["roots"].append(directive[1:])

                elif name == b"include":
                    frame["includes"].append(directive[1:])

            directive = []

        else:
            directive.append(match)

    if stack or directive:
        raise RuntimeError("Incomplete nginx configuration")

    matches = []

    for server in servers:
        for listen in server["listen"]:
            if not listen:
                continue

            address = listen[0]

            if (
                address == b"4408"
                or address.endswith(b":4408")
            ):
                matches.append(server)
                break

    if len(matches) != 1:
        raise RuntimeError(
            "Missing or ambiguous Fluidd server on port 4408"
        )

    server = matches[0]

    if server["includes"]:
        raise RuntimeError(
            "Fluidd server includes require manual review"
        )

    roots = server["roots"]

    if len(roots) != 1 or len(roots[0]) != 1:
        raise RuntimeError("Ambiguous Fluidd root directive")

    value = roots[0][0]
    path = value.group()

    if path == b"/usr/share/fluidd":
        state = "stock"

    elif path == b"/mnt/UDISK/fluidd":
        state = "migrated"

    else:
        raise RuntimeError("Unsupported Fluidd web root")

    return state, value.start(), value.end()


def fluidd_root_state(config):
    return fluidd_root_location(config)[0]


def fluidd_replace_root(config, destination):
    state, start, end = fluidd_root_location(config)

    allowed = {
        "stock": b"/usr/share/fluidd",
        "migrated": b"/mnt/UDISK/fluidd"
    }

    if destination not in allowed:
        raise RuntimeError("Invalid Fluidd root destination")

    result = (
        config[:start]
        + allowed[destination]
        + config[end:]
    )

    if fluidd_root_state(result) != destination:
        raise RuntimeError("Fluidd root replacement failed")

    return result


def fluidd_sync_directory(path):
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fluidd_write_config(path, content):
    import subprocess

    fd, temporary = tempfile.mkstemp(
        prefix=".fluidd-nginx-",
        dir=str(path.parent)
    )

    try:
        with os.fdopen(fd, "wb") as output:
            output.write(content)
            output.flush()
            os.fsync(output.fileno())

        shutil.copystat(str(path), temporary)

        subprocess.check_call([
            "nginx", "-t", "-c", temporary
        ])

        os.replace(temporary, str(path))
        fluidd_sync_directory(path.parent)

        subprocess.check_call(["nginx", "-t"])
        subprocess.check_call(["nginx", "-s", "reload"])

    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def fluidd_migrate():
    import time
    import uuid

    require_idle()

    if not os.path.ismount("/mnt/UDISK"):
        raise RuntimeError("UDISK not mounted")

    source = Path("/usr/share/fluidd")
    target = Path("/mnt/UDISK/fluidd")
    config = Path("/etc/nginx/nginx.conf")

    if config.is_symlink():
        raise RuntimeError("Unexpected nginx configuration symlink")

    original = config.read_bytes()
    state = fluidd_root_state(original)

    if state == "migrated":
        fluidd_manifest(target)
        verify_http("fluidd", target)
        print("PASS: Existing UDISK migration verified")
        return

    verify_http("fluidd", source)
    manifest = fluidd_manifest(source)

    if target.exists() or target.is_symlink():
        raise RuntimeError(
            "Existing inactive UDISK installation requires review"
        )

    required = sum(
        p.stat().st_size
        for p in source.rglob("*") if p.is_file()
    )

    if shutil.disk_usage("/mnt/UDISK").free < required + 33554432:
        raise RuntimeError("Insufficient UDISK storage")

    backup = Path("/mnt/UDISK/helper-script/backups") / (
        "fluidd-auto-migration-" +
        time.strftime("%Y%m%d-%H%M%S") +
        "-" + uuid.uuid4().hex[:8]
    )

    backup.mkdir()
    shutil.copy2(str(config), str(backup / "nginx.conf"))

    if (backup / "nginx.conf").read_bytes() != original:
        raise RuntimeError("Nginx backup verification failed")

    work = Path(tempfile.mkdtemp(
        prefix="fluidd-migration-", dir="/mnt/UDISK"
    ))

    candidate = work / "files"

    shutil.copytree(str(source), str(candidate))

    if fluidd_manifest(candidate) != manifest:
        raise RuntimeError("Migration copy verification failed")

    if fluidd_manifest(source) != manifest:
        raise RuntimeError("Original installation changed")

    require_idle()

    if config.read_bytes() != original:
        raise RuntimeError("Nginx configuration changed")

    candidate.rename(target)
    fluidd_sync_directory(target.parent)
    fluidd_sync_directory(work)
    os.sync()

    updated = fluidd_replace_root(
        original, "migrated"
    )

    try:
        fluidd_write_config(config, updated)
        time.sleep(3)
        verify_http("fluidd", target)

    except Exception:
        print("Migration failed; restoring original web root")
        fluidd_write_config(config, original)
        time.sleep(3)
        verify_http("fluidd", source)
        raise

    work.rmdir()

    print("PASS: Automatic Fluidd migration completed")
    print("Original installation retained:", source)
    print("Nginx backup:", backup)


def main():
    if len(sys.argv) == 2 and sys.argv[1] == "fluidd":
        import fluidd_transaction as transaction

        if not os.path.ismount("/mnt/UDISK"):
            raise RuntimeError("UDISK not mounted")

        root = Path("/mnt/UDISK")

        with transaction.transaction_lock(root):
            require_idle()

            if transaction.present(
                transaction.journal_path(root)
            ):
                result = transaction.recover(
                    root,
                    lambda path: verify_http("fluidd", path)
                )
                print("Pending transaction recovery:", result)

            return install_release()

    return install_release()


def install_release():
    if len(sys.argv) != 2 or sys.argv[1] not in PROJECTS:
        raise SystemExit("Usage: web_ui_release.py fluidd|mainsail")
    require_idle()
    name = sys.argv[1]
    repo, asset_name = PROJECTS[name]
    target = Path("/mnt/UDISK/fluidd") if name == "fluidd" else Path("/usr/share") / name
    if name == "fluidd":
        if not os.path.ismount("/mnt/UDISK"):
            raise RuntimeError("UDISK not mounted")
        config = Path("/etc/nginx/nginx.conf").read_text()
        fluidd_root_state(config.encode("utf-8"))
    if name != "fluidd" and (Path("/rom/usr/share") / name).exists():
        raise RuntimeError("Firmware-backed UI requires overlay-aware installer; no changes made")
    if target.is_symlink():
        raise RuntimeError("Refusing symlinked target")
    # Inspect the existing camera injection without changing live files.
    # Copy the exact existing script into the validated staging directory
    # before swapping the web UI. Unknown injections fail closed.
    camera_index = target / "index.html"
    if name == "fluidd" and fluidd_root_state(
        Path("/etc/nginx/nginx.conf").read_bytes()
    ) == "stock":
        camera_index = Path("/usr/share/fluidd/index.html")
    extract_camera_scripts(camera_index)
    release = get_json("https://api.github.com/repos/{}/releases/latest".format(repo))
    assets = [a for a in release.get("assets", []) if a.get("name") == asset_name]
    if len(assets) != 1:
        raise RuntimeError("Official release archive not found; no changes made")
    asset = assets[0]
    if asset.get("size", 0) > MAX_ZIP:
        raise RuntimeError("Release archive exceeds size limit")
    url = asset["browser_download_url"]
    if not url.startswith("https://github.com/{}/releases/download/".format(repo)):
        raise RuntimeError("Unexpected release download host/path")
    version = release.get("tag_name", "unknown")
    approved = {"fluidd": "v1.38.1", "mainsail": "v2.19.0"}
    if version != approved[name]:
        raise RuntimeError("Release not approved for live compatibility testing")
    print("Selected official {} release: {}".format(name, version))
    print("Target: {}".format(target))
    if input("Type INSTALL to stage and replace this web UI only: ").strip() != "INSTALL":
        print("Cancelled; no changes made")
        raise SystemExit(2)

    if name == "fluidd":
        fluidd_migrate()
        camera_index = target / "index.html"

    # Download to UDISK; only the final promotion tree needs the target filesystem.
    if not os.path.ismount("/mnt/UDISK"):
        raise RuntimeError("UDISK is not mounted; refusing to stage on system storage")
    work = Path(tempfile.mkdtemp(prefix="helper-ui-" + name + "-", dir="/mnt/UDISK"))
    promotion = None
    backup = target.with_name(target.name + ".previous-helper")
    if name == "fluidd":
        import time
        import uuid
        backup = target.with_name(
            target.name + ".previous-helper-" +
            time.strftime("%Y%m%d-%H%M%S") + "-" +
            uuid.uuid4().hex[:8]
        )
    swapped = False
    try:
        archive = work / "release.zip"
        request = urllib.request.Request(url, headers={"User-Agent": "K2Plus-Helper-Release-Installer"})
        with urllib.request.urlopen(request, timeout=40) as response, archive.open("wb") as out:
            total = 0
            while True:
                block = response.read(1024 * 1024)
                if not block:
                    break
                total += len(block)
                if total > MAX_ZIP:
                    raise RuntimeError("Archive exceeded size limit")
                out.write(block)
        if name == "fluidd" and total != asset.get("size"):
            raise RuntimeError("Downloaded archive size mismatch")
        stage = work / "files"
        stage.mkdir()
        members = validate_release_archive(archive)
        expanded = sum(m.file_size for m in members)
        if shutil.disk_usage(str(target.parent)).free < expanded + 32 * 1024 * 1024:
            raise RuntimeError("Insufficient overlay space for safe promotion")
        with zipfile.ZipFile(str(archive)) as z:
            z.extractall(str(stage))
        if not (stage / "index.html").is_file():
            raise RuntimeError("Release missing index.html; original installation untouched")
        preserved_camera = preserve_camera_scripts(camera_index, stage / "index.html")
        if preserved_camera:
            print("Preserved existing camera UI script in staged {} release".format(name))
        if backup.exists() or backup.is_symlink():
            raise RuntimeError("Previous rollback backup exists: " + str(backup))
        # Write metadata in the staging tree, before any live directory swap.
        # A failure here must leave the existing UI and camera untouched.
        (stage / ".helper-release-version").write_text(version + "\n")
        promotion = Path(tempfile.mkdtemp(prefix="." + name + "-promote-", dir=str(target.parent)))
        local_stage = promotion / "files"
        shutil.copytree(stage, local_stage)
        if extract_camera_scripts(local_stage / "index.html") != extract_camera_scripts(camera_index):
            raise RuntimeError("Camera preservation verification failed")
        require_idle()
        verify_http(name, target)
        if name == "fluidd":
            import fluidd_transaction as transaction

            root = target.parent

            atomic_stage = root / (
                ".fluidd-stage-" + uuid.uuid4().hex
            )

            if transaction.present(atomic_stage):
                raise RuntimeError("Atomic stage collision")

            if fluidd_manifest(local_stage) != fluidd_manifest(stage):
                raise RuntimeError("Staged copy mismatch")

            local_stage.rename(atomic_stage)
            fluidd_sync_directory(root)
            fluidd_sync_directory(promotion)

            record = transaction.prepare(root, atomic_stage)

            result = transaction.commit(
                root,
                lambda path: verify_http("fluidd", path)
            )

            if result != "committed":
                raise RuntimeError("Atomic commit incomplete")

            _, _, rollback = transaction.transaction_paths(
                root, record
            )

            print("Installed Fluidd:", version)
            print("Verified rollback directory:", rollback)
            print("Atomic transaction committed")
            print("No services restarted")

            return

        swapped = promote_staged_ui(local_stage, target, backup)
        try:
            verify_http(name, target)
        except Exception:
            if swapped:
                target.rename(local_stage)
                backup.rename(target)
                verify_http(name, target)
                print("Original UI restored after failed health check")
            raise
        print("Installed {} {}. Rollback directory: {}".format(name, version, backup if swapped else "none"))
        print("No nginx, Moonraker, Klipper or camera services were restarted.")
    finally:
        if promotion is not None:
            if name == "fluidd" and (
                not target.is_dir() or
                (sys.exc_info()[0] is not None and backup.exists())
            ):
                print("Recovery files retained at: {}".format(promotion))
                print("Rollback location: {}".format(backup))
            else:
                shutil.rmtree(str(promotion), ignore_errors=True)
        shutil.rmtree(str(work), ignore_errors=True)

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.stderr.write("ERROR: {}\n".format(exc))
        sys.exit(1)

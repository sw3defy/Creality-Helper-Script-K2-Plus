#!/usr/bin/env python3
"""Owner-controlled modular releases. Runtime packages never contain user state.

Release trust is the fixed GitHub repository, its published release tag, the
resolved commit, and the manifest at that commit. Local hashes alone are not a
publisher signature. All mutation uses the existing recovery transactions.
"""

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPOSITORY = "sw3defy/Creality-Helper-Script-K2-Plus"
MAX_MANIFEST = 1024 * 1024
MAX_ARCHIVE = 64 * 1024 * 1024
READ_CHUNK = 64 * 1024
SHA = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
VERSION = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)(-dev)?\Z")

# Paths are existing core *installation* paths, never paths supplied by a
# remote package. Recovery, service supervision and stock code stay in core.
PAYLOAD = "scripts/stock-first-feature-payload/"
MODULES = {
    "fluidd": (PAYLOAD + "fluidd-server.py",),
    "mainsail": (PAYLOAD + "mainsail-server.py",),
    "camera": tuple(PAYLOAD + name for name in (
        "camera-server.py", "camera-gateway.py", "camera-viewer.html",
        "camera-viewer.css", "camera-viewer.js", "camera-go2rtc.yaml.template")),
    "input-shapers": ("scripts/stock-first-shaper-analysis.py",),
    "timelapse": tuple(PAYLOAD + name for name in (
        "timelapse-component.py", "timelapse-standalone-server.py",
        "timelapse-standalone-manifest.json")),
    "helixscreen": ("scripts/stock-first-helixscreen-plan.py",),
    "entware": ("scripts/stock-first-entware.py",),
    "octoeverywhere": ("scripts/stock-first-companions.py", "scripts/companion-octoeverywhere-lock.json"),
    "mobileraker": ("scripts/stock-first-companions.py", "scripts/companion-mobileraker-lock.json"),
    "github-backup": ("scripts/stock-first-github-backup.py", "scripts/stock-first-git-backup.py",
                      "scripts/stock-first-backup-formats.py"),
    "config-backup": ("scripts/stock-first-config-backup.py",),
    "config-restore": ("scripts/stock-first-config-restore.py",),
}
REQUIRES = {"timelapse": ("camera",), "github-backup": ("entware",)}
OFFICIAL_ASSETS = {
    "fluidd": ("fluidd-core/fluidd", "fluidd.zip"),
    "mainsail": ("mainsail-crew/mainsail", "mainsail.zip"),
    "camera": ("AlexxIT/go2rtc", "go2rtc_linux_arm"),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def component_digest(manifest):
    """Match the guarded updater's canonical source-component identity."""
    records = sorted((name, value) for name, value in manifest["files"].items()
                     if name != "development-install.sh")
    return digest(json.dumps(records, sort_keys=True, separators=(",", ":")).encode())


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate release metadata field.")
        result[key] = value
    return result


def decode(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def version(value):
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Invalid component version.")
    return tuple(map(int, match.groups()[:3])) + (not bool(match.group(4)),)


def module_id(name):
    if name not in MODULES:
        raise ValueError("Unknown feature component.")
    return "module-" + name


def module_manifest(name, release_version, minimum_core, files):
    module_id(name)
    version(release_version)
    version(minimum_core)
    if (set(files) != set(MODULES[name]) or
            not all(isinstance(v, str) and SHA.fullmatch(v) for v in files.values())):
        raise ValueError("Feature release does not match its approved component paths.")
    return {"schema": 1, "component": name, "version": release_version,
            "minimum_core": minimum_core, "requires": list(REQUIRES.get(name, ())), "files": files}


def validate_manifest(value, component, core):
    if not isinstance(value, dict) or set(value) != {
            "schema", "component", "version", "minimum_core", "requires", "files",
            "archive", "archive_sha256", "archive_size"}:
        raise ValueError("Invalid release manifest.")
    if value["schema"] != 1 or value["component"] != component:
        raise ValueError("Release identity differs from the requested component.")
    version(value["version"])
    if not isinstance(value["files"], dict):
        raise ValueError("Invalid release file inventory.")
    if component == "core":
        if (value["minimum_core"] is not None or value["requires"] != [] or
                "scripts/stock-first-bootstrap.py" not in value["files"] or
                any(not safe_path(p) for p in value["files"])):
            raise ValueError("Core release layout is incompatible.")
    else:
        expected = module_manifest(component, value["version"], value["minimum_core"], value["files"])
        if value["requires"] != expected["requires"]:
            raise ValueError("Feature dependencies differ from the approved definition.")
        if version(core.APP_VERSION) < version(value["minimum_core"]):
            raise ValueError("The feature requires a newer core.")
    if (not all(isinstance(v, str) and SHA.fullmatch(v) for v in value["files"].values()) or
            value["archive"] != "{}-{}.zip".format(component, value["version"]) or
            not isinstance(value["archive_sha256"], str) or not SHA.fullmatch(value["archive_sha256"]) or
            type(value["archive_size"]) is not int or not 0 < value["archive_size"] <= MAX_ARCHIVE):
        raise ValueError("Invalid release archive identity.")
    return value


def safe_path(path):
    return (path == "development-install.sh" or
            isinstance(path, str) and len(path) <= 240 and
            path.startswith(("scripts/", "features/", "tools/", "moonraker-candidate/", "core/legacy/")) and
            "\\" not in path and all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) and p not in (".", "..")
                                     for p in path.split("/")))


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urllib.parse.urlsplit(newurl)
        if (url.scheme != "https" or url.username or url.password or url.port not in (None, 443) or
                url.hostname not in ("github.com", "api.github.com", "raw.githubusercontent.com",
                                     "release-assets.githubusercontent.com", "objects.githubusercontent.com")):
            raise ValueError("Unapproved release redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def read_bounded(stream, limit):
    """Read at most limit + 1 bytes without allocating the limit up front."""
    data = bytearray()
    while len(data) <= limit:
        block = stream.read(min(READ_CHUNK, limit + 1 - len(data)))
        if not block:
            break
        data.extend(block)
    return bytes(data)


def copy_bounded(stream, output=None, limit=MAX_ARCHIVE):
    """Hash and optionally copy a release without retaining its payload in RAM."""
    checksum = hashlib.sha256()
    size = 0
    while True:
        block = stream.read(min(READ_CHUNK, limit + 1 - size))
        if not block:
            return checksum.hexdigest()
        size += len(block)
        if size > limit:
            raise ValueError("Release response exceeds its size limit.")
        checksum.update(block)
        if output is not None:
            output.write(block)


def open_release(url):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in ("api.github.com", "raw.githubusercontent.com", "github.com")
            or parsed.username or parsed.password or parsed.port not in (None, 443)):
        raise ValueError("Unapproved release address.")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), ReleaseRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": "Sw3Defy-Helper-Script",
                                                 "Accept": "application/vnd.github+json"})
    return opener.open(request, timeout=15)


def fetch(url, limit):
    with open_release(url) as response:
        data = read_bounded(response, limit)
    if len(data) > limit:
        raise ValueError("Release response exceeds its size limit.")
    return data


def _api(path, get):
    return decode(get("https://api.github.com/repos/" + REPOSITORY + "/" + path, MAX_MANIFEST))


def discover(component, core, *, get=fetch, allow_development=False):
    """Resolve an owner-published tag to an immutable commit and its manifest.

    The manifest is read from the resolved commit, not from an untrusted asset.
    Development releases require an explicit development opt-in.
    """
    if component != "core":
        module_id(component)
    prefix = "core-v" if component == "core" else "feature-" + component + "-v"
    releases = _api("releases?per_page=100", get)
    if not isinstance(releases, list):
        raise ValueError("Invalid GitHub release listing.")
    candidates = []
    for release in releases:
        tag = release.get("tag_name", "")
        bundled = component != "core" and isinstance(tag, str) and tag.startswith("core-v") and any(
            a.get("name", "").startswith(component + "-") and a.get("name", "").endswith(".zip")
            for a in release.get("assets", ()) if isinstance(a, dict))
        tag_prefix = "core-v" if bundled else prefix
        if (not isinstance(tag, str) or not tag.startswith(tag_prefix) or release.get("draft") is not False or
                (release.get("prerelease") is not False and not allow_development)):
            continue
        try:
            number = version(tag[len(tag_prefix):])
        except ValueError:
            continue
        if number[-1] is False and not allow_development:
            continue
        candidates.append((number, tag, bundled))
    if not candidates:
        raise ValueError("No approved published release is available for this component.")
    # A dedicated feature release takes precedence over a bundled bootstrap
    # release. Component versions in bundled releases need not match core.
    dedicated = [candidate for candidate in candidates if not candidate[2]]
    _number, tag, bundled = max(dedicated or candidates)
    commit = _api("commits/" + tag, get).get("sha")
    if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
        raise ValueError("The release tag could not be resolved to a commit.")
    url = "https://raw.githubusercontent.com/{}/{}/manifests/releases/{}.json".format(REPOSITORY, commit, component)
    raw = get(url, MAX_MANIFEST)
    manifest = validate_manifest(decode(raw), component, core)
    if not bundled and manifest["version"] != tag[len(prefix):]:
        raise ValueError("The published tag and manifest versions differ.")
    return {"tag": tag, "commit": commit, "manifest": manifest}


def archive_bytes(release, *, get=fetch):
    manifest = release["manifest"]
    url = "https://github.com/{}/releases/download/{}/{}".format(REPOSITORY, release["tag"], manifest["archive"])
    data = get(url, manifest["archive_size"])
    if len(data) != manifest["archive_size"] or digest(data) != manifest["archive_sha256"]:
        raise ValueError("Release archive failed its manifest integrity check.")
    return data


@contextlib.contextmanager
def official_payload(install, core, feature, release_version, sha256, *, get=fetch):
    """Reuse a verified staged upstream asset or download its exact pinned bytes.

    The caller obtains consent before this function. Temporary downloads never
    become owned files until the existing feature transaction publishes them.
    """
    if feature not in OFFICIAL_ASSETS or not isinstance(sha256, str) or not SHA.fullmatch(sha256):
        raise ValueError("Invalid upstream package identity.")
    version(release_version)
    repo, name = OFFICIAL_ASSETS[feature]
    staged = os.path.join(os.path.dirname(install), ".stock-first-staging",
                          feature + "-v" + release_version, name)
    current = os.path.dirname(install)
    core.reject_symlink_components(current)
    for part in (".stock-first-staging", feature + "-v" + release_version, name):
        current = os.path.join(current, part)
        if not os.path.lexists(current):
            break
        core.reject_symlink_components(current)
    if os.path.lexists(staged):
        core.secure_file(staged, exact_mode=None)
        with open(staged, "rb") as stream:
            actual = copy_bounded(stream)
        if actual != sha256:
            raise ValueError("The staged upstream package differs from its pin.")
        yield staged
        return
    url = "https://github.com/{}/releases/download/v{}/{}".format(repo, release_version, name)
    with tempfile.TemporaryDirectory(prefix=".stock-first-payload-", dir=os.path.dirname(install)) as root:
        path = os.path.join(root, name)
        # The injectable getter is used by offline fixtures. Live assets stream
        # straight to private staging, with the same size and digest checks.
        with (open_release(url) if get is fetch else io.BytesIO(get(url, MAX_ARCHIVE))) as response:
            with open(path, "xb") as stream:
                actual = copy_bounded(response, stream)
        if actual != sha256:
            raise ValueError("The upstream package differs from its pin.")
        os.chmod(path, 0o600)
        yield path


def unpack(data, files):
    """Read exact regular entries only. Never extract paths supplied by a ZIP."""
    result = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        if len(entries) != len(files):
            raise ValueError("Release archive has unexpected entries.")
        total = 0
        for entry in entries:
            name = entry.filename
            kind = stat.S_IFMT(entry.external_attr >> 16)
            total += entry.file_size
            if (name not in files or name in result or entry.is_dir() or
                    kind not in (0, stat.S_IFREG) or entry.flag_bits & 1 or
                    entry.file_size > MAX_ARCHIVE or total > MAX_ARCHIVE):
                raise ValueError("Unsafe release archive entry.")
            with archive.open(entry) as stream:
                content = stream.read(entry.file_size + 1)
            if len(content) != entry.file_size or digest(content) != files[name]:
                raise ValueError("Release component differs from the trusted manifest.")
            result[name] = content
    return result


def _write(root, relative, data):
    path = os.path.join(root, *relative.split("/"))
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    with open(path, "xb") as stream:
        stream.write(data)
    os.chmod(path, 0o700)


# These modules form the execution environment for a core transaction. When
# all but the bootstrap are unchanged, the installed tree supplies them.
CORE_CONTROLS = frozenset((
    "scripts/stock-first-bootstrap.py", "scripts/stock-first-core-components.py",
    "scripts/stock-first-ui.py", "scripts/stock-first-reference.py",
    "scripts/integrity/stock-baseline.py", "scripts/integrity/stock-integrity-check.py",
))


def git_blob(commit, source, expected, *, get=fetch):
    """Read one Git blob at the resolved release commit, without a checkout.

    Frozen migration sources can live under core/legacy. Both locations are
    bound to the same approved digest; neither is accepted on its own.
    """
    if (not isinstance(commit, str) or not COMMIT.fullmatch(commit) or not safe_path(source) or
            not isinstance(expected, str) or not SHA.fullmatch(expected)):
        raise ValueError("Invalid Git component identity.")
    base = "https://raw.githubusercontent.com/{}/{}/".format(REPOSITORY, commit)
    for path in (source, "core/legacy/" + source):
        try:
            data = get(base + urllib.parse.quote(path, safe="/"), MAX_ARCHIVE)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                continue
            raise
        if len(data) <= MAX_ARCHIVE and digest(data) == expected:
            return data
    raise ValueError("Git component differs from the approved release: " + source)


def owned_bytes(core, install, entry):
    """Read a registered file once through a no-follow, identity-checked fd."""
    relative = entry["path"]
    path = os.path.join(install, *relative.split("/"))
    core.reject_symlink_components(path)
    core.secure_file(path, entry["mode"])
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        stamp = core._registry_file_stamp(info)
        if (info.st_nlink != 1 or info.st_uid != entry["uid"] or
                info.st_gid != entry["gid"]):
            raise ValueError("An owned component has unsafe metadata.")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = read_bounded(stream, MAX_ARCHIVE)
        if (len(data) > MAX_ARCHIVE or digest(data) != entry["sha256"] or
                core._registry_file_stamp(os.fstat(fd)) != stamp or
                core._registry_file_stamp(os.lstat(path)) != stamp):
            raise ValueError("An owned component changed while reading.")
        return data
    finally:
        os.close(fd)


def _incoming_bootstrap(data, manifest, current, filename):
    """Validate and compile the pinned bootstrap once for this update."""
    tree = ast.parse(data, filename=filename)
    metadata = current._package_literals(
        tree, ("APP_VERSION", "SOURCE_COMPONENTS", "RECOVERY_STORE", "RECOVERY_SUPPORT"))
    mapping = metadata["SOURCE_COMPONENTS"]
    if (metadata["APP_VERSION"] != manifest["version"] or not isinstance(mapping, dict) or
            set(mapping) != set(manifest["files"]) - {"development-install.sh"} or
            len(set(mapping.values())) != len(mapping) or
            any(not safe_path(src) or not isinstance(dst, str) or
                not re.fullmatch(r"(?:bin|scripts|references)/[A-Za-z0-9_./-]+", dst) or
                any(part in ("", ".", "..") for part in dst.split("/"))
                for src, dst in mapping.items()) or
            any(mapping.get(src) != dst for src, dst in current.SOURCE_COMPONENTS.items())):
        raise ValueError("The core layout requires a separate guarded migration.")
    code = compile(tree, filename, "exec", dont_inherit=True)
    return mapping, (digest(data), code, metadata)


def load_incoming(root, core, manifest, *, validation=None):
    """Execute only the bootstrap bytes bound to the published inventory."""
    import types
    relative = "scripts/stock-first-bootstrap.py"
    data = owned_bytes(core, root, {"path": relative, "sha256": manifest["files"][relative],
                                  "mode": 0o700, "uid": 0, "gid": 0})
    module = types.ModuleType("stock_first_incoming_core")
    module.__file__ = os.path.join(root, *relative.split("/"))
    expected = manifest["files"][relative]
    if validation is not None:
        checked_digest, code, metadata = validation
        if checked_digest != expected or not isinstance(code, type((lambda: None).__code__)):
            raise ValueError("The compiled bootstrap identity differs from the release.")
    else:
        code = compile(data, module.__file__, "exec", dont_inherit=True)
    exec(code, module.__dict__)
    if validation is not None:
        module._BOOTSTRAP_VALIDATION = (expected, metadata)
    return module


@contextlib.contextmanager
def prepare_core(install, core, release, *, get=fetch):
    """Stage changed Git blobs and the small execution environment only.

    Unchanged installed components stay in place. The incoming updater
    verifies their live ownership and content under its transaction lock.
    """
    manifest = validate_manifest(release["manifest"], "core", core)
    commit = release.get("commit")
    if not isinstance(commit, str) or not COMMIT.fullmatch(commit):
        raise ValueError("The core release has no verified Git commit.")
    registry_path = os.path.join(install, core.REGISTRY_NAME)
    core.reject_symlink_components(registry_path)
    core.secure_file(registry_path, 0o600)
    registry = core.load_json_unique(registry_path)
    core.validate_registry_data(registry, install, verify_files=False)
    entries = {item["path"]: item for item in
               registry["features"][core.CORE_FEATURE_ID]["owned_paths"]}
    bootstrap = "scripts/stock-first-bootstrap.py"
    target = core.SOURCE_COMPONENTS[bootstrap]
    old = entries.get(target)
    expected = manifest["files"][bootstrap]
    bootstrap_data = (owned_bytes(core, install, old) if old and old["sha256"] == expected
                      else git_blob(commit, bootstrap, expected, get=get))
    with tempfile.TemporaryDirectory(prefix=".stock-first-release-", dir=os.path.dirname(install)) as root:
        os.chmod(root, 0o700)
        _write(root, bootstrap, bootstrap_data)
        mapping, validation = _incoming_bootstrap(
            bootstrap_data, manifest, core, os.path.join(root, bootstrap))
        reuse_controls = all(
            source == bootstrap or (entries.get(mapping[source]) is not None and
                                    entries[mapping[source]]["sha256"] == manifest["files"][source])
            for source in CORE_CONTROLS.intersection(mapping))
        downloads = []
        for source, target in sorted(mapping.items()):
            if source == bootstrap:
                continue
            expected = manifest["files"][source]
            old = entries.get(target)
            unchanged = old is not None and old["sha256"] == expected
            if unchanged and (source not in CORE_CONTROLS or reuse_controls):
                continue
            if unchanged:
                _write(root, source, owned_bytes(core, install, old))
            else:
                downloads.append((source, expected))
        # Stage each verified blob before fetching the next. Futures retain
        # their results and parallel reads can exhaust the printer's RAM.
        for source, expected in downloads:
            _write(root, source, git_blob(commit, source, expected, get=get))
        yield root, validation


def install_module(manager, core, component, release, *, get=fetch):
    """Publish only changed code for the selected dormant release module."""
    manifest = validate_manifest(release["manifest"], component, core)
    owner = module_id(component)
    registry_path = os.path.join(manager.app_root, core.REGISTRY_NAME)
    core.reject_symlink_components(registry_path)
    core.secure_file(registry_path, 0o600)
    registry = core.load_json_unique(registry_path)
    core.validate_registry_data(registry, manager.app_root, verify_files=False)
    record = registry["features"].get(owner)
    if record and version(record["version"]) >= version(manifest["version"]):
        raise ValueError("The installed component is already current or newer.")
    if record and record["transaction_state"] != "disabled":
        raise ValueError("A release module must be disabled before updating.")
    inverse = {target: source for source, target in core.SOURCE_COMPONENTS.items()}
    if not all(path in inverse for path in manifest["files"]):
        raise ValueError("The feature release requires a newer core layout.")
    base = "features/" + owner + "/"
    embedded = {k: manifest[k] for k in ("schema", "component", "version", "minimum_core", "requires", "files")}
    raw = (json.dumps(embedded, sort_keys=True, separators=(",", ":")) + "\n").encode()
    existing = {item["path"]: item for item in record["owned_paths"]} if record else {}
    wanted = {base + "manifest.json"} | {base + "files/" + path for path in manifest["files"]}
    same_layout = bool(record) and set(existing) == wanted
    files = {}
    manifest_path = base + "manifest.json"
    if not same_layout or existing[manifest_path]["sha256"] != digest(raw):
        files[manifest_path] = (raw, digest(raw), 0o600)
    for path, expected in sorted(manifest["files"].items()):
        target = base + "files/" + path
        old = existing.get(target)
        if same_layout and old["sha256"] == expected:
            continue
        data = (owned_bytes(core, manager.app_root, old) if old and old["sha256"] == expected
                else git_blob(release["commit"], inverse[path], expected, get=get))
        files[target] = (data, expected, 0o600)
    if same_layout:
        return manager.transact_feature_components(owner, files, version=manifest["version"],
                                                  confirm=lambda _message: True)
    return manager.transact_static_feature("update" if record else "install", owner,
        version=manifest["version"], files=files, confirm=lambda _message: True)


def resolve(root, core, registry, component, target):
    """Return a verified optional module path, or None for the legacy core copy."""
    owner = module_id(component)
    if target not in MODULES[component]:
        raise ValueError("Component path is outside the feature definition.")
    feature = registry["features"].get(owner)
    if not feature:
        return None
    if feature["transaction_state"] != "disabled":
        raise ValueError("Unexpected module runtime state.")
    entries = {item["path"]: item for item in feature["owned_paths"]}
    base = "features/" + owner + "/"
    expected = {base + "manifest.json"} | {base + "files/" + p for p in MODULES[component]}
    if set(entries) != expected:
        raise ValueError("Installed module layout differs from its definition.")
    def read(relative):
        path = os.path.join(root, *relative.split("/"))
        core.reject_symlink_components(path)
        core.secure_file(path, exact_mode=0o600)
        if core._registry_entry(root, relative) != entries[relative]:
            raise ValueError("Installed module differs from its ownership record.")
        with open(path, "rb") as stream:
            return path, stream.read(MAX_MANIFEST + 1)
    _path, raw = read(base + "manifest.json")
    if len(raw) > MAX_MANIFEST:
        raise ValueError("Installed module manifest is too large.")
    manifest = decode(raw)
    expected_manifest = module_manifest(component, feature["version"], manifest["minimum_core"], manifest["files"])
    if manifest != expected_manifest or version(core.APP_VERSION) < version(manifest["minimum_core"]):
        raise ValueError("Installed module manifest is incompatible.")
    path, data = read(base + "files/" + target)
    if digest(data) != manifest["files"][target]:
        raise ValueError("Installed module content differs from its manifest.")
    return path

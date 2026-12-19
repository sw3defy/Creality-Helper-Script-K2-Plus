#!/usr/bin/env python3
"""Owner-controlled modular releases. Runtime packages never contain user state.

Release trust is the fixed GitHub repository, its published release tag, the
resolved commit, and the manifest at that commit. Local hashes alone are not a
publisher signature. All mutation uses the existing recovery transactions.
"""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import urllib.parse
import urllib.request
import zipfile

REPOSITORY = "sw3defy/Creality-Helper-Script-K2-Plus"
GIT_URL = "https://github.com/" + REPOSITORY + ".git"
MAX_MANIFEST = 1024 * 1024
MAX_ARCHIVE = 64 * 1024 * 1024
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


def fetch(url, limit):
    parsed = urllib.parse.urlsplit(url)
    if (parsed.scheme != "https" or parsed.hostname not in ("api.github.com", "raw.githubusercontent.com", "github.com")
            or parsed.username or parsed.password or parsed.port not in (None, 443)):
        raise ValueError("Unapproved release address.")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), ReleaseRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": "Sw3Defy-Helper-Script",
                                                 "Accept": "application/vnd.github+json"})
    with opener.open(request, timeout=15) as response:
        data = response.read(limit + 1)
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
            data = stream.read(MAX_ARCHIVE + 1)
        if len(data) > MAX_ARCHIVE or digest(data) != sha256:
            raise ValueError("The staged upstream package differs from its pin.")
        yield staged
        return
    url = "https://github.com/{}/releases/download/v{}/{}".format(repo, release_version, name)
    data = get(url, MAX_ARCHIVE)
    if digest(data) != sha256:
        raise ValueError("The upstream package differs from its pin.")
    with tempfile.TemporaryDirectory(prefix=".stock-first-payload-", dir=os.path.dirname(install)) as root:
        path = os.path.join(root, name)
        with open(path, "xb") as stream:
            stream.write(data)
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


def _git(git, directory, args, data=None):
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": directory,
           "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"}
    command = [git, "-c", "core.hooksPath=" + os.devnull, "-c", "protocol.file.allow=never",
               "-c", "protocol.ext.allow=never", "-C", directory] + args
    result = subprocess.run(command, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=env, check=False)
    if result.returncode:
        raise RuntimeError("Git could not retrieve the approved release.")
    return result.stdout


def system_git():
    """Use a protected system Git, or the verified archive transport."""
    for candidate in ("/usr/bin/git", "/bin/git"):
        path = os.path.realpath(candidate)
        try:
            info = os.stat(path)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022 or not info.st_mode & 0o111:
                continue
            parent = os.path.dirname(path)
            while parent != "/":
                info = os.stat(parent)
                if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                    raise ValueError("Unsafe Git directory.")
                parent = os.path.dirname(parent)
            return path
        except (OSError, ValueError):
            continue
    return None


def git_core(root, install, core, release, git):
    """Fetch only changed core blobs into an isolated repository.

    Unchanged files are copied only from their live, verified ownership records.
    The existing guarded updater independently validates the resulting package.
    """
    manifest = release["manifest"]
    records = {e["path"]: e for e in core.load_json_unique(
        os.path.join(install, core.REGISTRY_NAME))["features"][core.CORE_FEATURE_ID]["owned_paths"]}
    repository = os.path.join(root, "git")
    os.mkdir(repository, 0o700)
    _git(git, repository, ["init", "--bare"])
    _git(git, repository, ["remote", "add", "origin", GIT_URL])
    _git(git, repository, ["fetch", "--depth=1", "--no-tags", "--filter=blob:none", "origin", release["commit"]])
    if _git(git, repository, ["rev-parse", "FETCH_HEAD"]).decode().strip() != release["commit"]:
        raise ValueError("Fetched Git commit differs from the approved release.")
    # Bind the Git object to the very manifest resolved over HTTPS.
    tracked = _git(git, repository, ["show", release["commit"] + ":manifests/releases/core.json"])
    if decode(tracked) != manifest:
        raise ValueError("Git release manifest differs from the approved manifest.")
    # The migration package uses frozen compatibility sources at canonical
    # installation paths. Read those Git blobs from their actual source path.
    legacy = set(_git(git, repository, ["ls-tree", "-r", "--name-only", release["commit"],
                                       "--", "core/legacy"]).decode().splitlines())
    changed = []
    for source in sorted(manifest["files"]):
        target = core.SOURCE_COMPONENTS.get(source)
        record = records.get(target) if target else None
        if record and record["sha256"] == manifest["files"][source]:
            core.reject_symlink_components(os.path.join(install, *target.split("/")))
            if core._registry_entry(install, target) != record:
                raise ValueError("An unchanged core component differs from its ownership record.")
            with open(os.path.join(install, *target.split("/")), "rb") as stream:
                data = stream.read(MAX_ARCHIVE + 1)
        else:
            changed.append(source)
            continue
        if digest(data) != manifest["files"][source]:
            raise ValueError("Core component changed while preparing the release.")
        _write(root, source, data)
    for source in sorted(changed):
        legacy_source = "core/legacy/" + source
        git_source = legacy_source if legacy_source in legacy else source
        data = _git(git, repository, ["show", release["commit"] + ":" + git_source])
        if len(data) > MAX_ARCHIVE or digest(data) != manifest["files"][source]:
            raise ValueError("Git component differs from the approved manifest.")
        _write(root, source, data)


@contextlib.contextmanager
def prepare_core(install, core, release, *, git=None, get=fetch):
    """Use Git when available; the verified release archive is the fallback."""
    validate_manifest(release["manifest"], "core", core)
    with tempfile.TemporaryDirectory(prefix=".stock-first-release-", dir=os.path.dirname(install)) as root:
        os.chmod(root, 0o700)
        if git:
            try:
                git_core(root, install, core, release, git)
            except (OSError, RuntimeError, ValueError):
                # Never reuse a partially prepared Git tree for the archive.
                for name in os.listdir(root):
                    path = os.path.join(root, name)
                    if os.path.isdir(path) and not os.path.islink(path):
                        shutil.rmtree(path)
                    else:
                        os.unlink(path)
        if not os.path.exists(os.path.join(root, "scripts", "stock-first-bootstrap.py")):
            contents = unpack(archive_bytes(release, get=get), release["manifest"]["files"])
            for path, data in contents.items():
                _write(root, path, data)
        yield root


def install_module(manager, core, component, release, *, get=fetch):
    """Install/update code only; running features and private data are untouched."""
    manifest = validate_manifest(release["manifest"], component, core)
    contents = unpack(archive_bytes(release, get=get), manifest["files"])
    owner = module_id(component)
    record = core.load_json_unique(os.path.join(manager.app_root, core.REGISTRY_NAME))["features"].get(owner)
    if record and version(record["version"]) >= version(manifest["version"]):
        raise ValueError("The installed component is already current or newer.")
    base = "features/" + owner + "/"
    embedded = {k: manifest[k] for k in ("schema", "component", "version", "minimum_core", "requires", "files")}
    raw = (json.dumps(embedded, sort_keys=True, separators=(",", ":")) + "\n").encode()
    files = {base + "manifest.json": (raw, digest(raw), 0o600)}
    files.update({base + "files/" + path: (data, digest(data), 0o600) for path, data in contents.items()})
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

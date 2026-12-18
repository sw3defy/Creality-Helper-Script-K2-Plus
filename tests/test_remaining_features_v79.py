import base64
import importlib.util
import json
import io
import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest
import zipfile


def module(name):
    spec = importlib.util.spec_from_file_location(name, "scripts/stock-first-" + name + ".py")
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


shaper = module("shaper-analysis")
entware = module("entware")
github = module("github-backup")
companions = module("companions")
git = module("git-backup")
backup = module("config-backup")
service = module("feature-service")
core = module("bootstrap")


class ShaperTests(unittest.TestCase):
    def test_native_psd_and_model_comparison(self):
        rows = shaper.parse_psd("freq,psd_x,psd_y,psd_z,psd_xyz\n"
                                "30,1,1,1,3\n40,4,4,4,12\n50,1,1,1,3\n")
        result = shaper.analyze(rows)
        self.assertEqual(result["peak_hz"], 40)
        self.assertEqual([x["type"] for x in result["comparisons"]], ["ZV", "ZVD"])
        for kind in ("ZV", "ZVD"):
            self.assertLess(shaper._residual(40, 0.1, shaper._impulses(kind, 40, 0.1)), 1e-10)
        self.assertIn("<svg", shaper.render_report([("<unsafe>", rows)]))
        self.assertNotIn("<unsafe>", shaper.render_report([("<unsafe>", rows)]))
        comparison = shaper.compare(rows, rows)
        self.assertEqual(comparison, {"peak_difference_hz": 0, "power_ratio": 1, "centroid_shift_hz": 0})
        self.assertIn("Spectrum comparison", shaper.render_report([("A", rows), ("B", rows)]))

    def test_rejects_nonfinite_and_unordered_data(self):
        for values in ("1,1,1,1,1\n2,1,1,1,NaN\n3,1,1,1,1",
                       "3,1,1,1,1\n2,1,1,1,1\n1,1,1,1,1"):
            with self.assertRaises(ValueError):
                shaper.parse_psd("freq,psd_x,psd_y,psd_z,psd_xyz\n" + values)


class EntwareTests(unittest.TestCase):
    def test_prefix_and_architecture_boundaries(self):
        self.assertTrue(entware.compatible("armv7l"))
        self.assertFalse(entware.compatible("x86_64"))
        for name in ("../etc/passwd", "opt/../etc/passwd", "/opt/bin/git", "opt//bin/git"):
            with self.assertRaises(ValueError):
                entware._name(name)
        with self.assertRaises(ValueError):
            entware.build_payloads(fetch=lambda _name: b"bad")


class CompanionPlanTests(unittest.TestCase):
    def test_isolated_launches_do_not_write_native_configuration(self):
        for feature in companions.SPECS:
            plan = companions.launch_plan(feature, "/owned/" + feature, "/state/" + feature)
            self.assertEqual(plan["argv"][1], "-B")
            self.assertEqual(plan["environment"]["PYTHONNOUSERSITE"], "1")
        plan = companions.launch_plan("octoeverywhere", "/owned/octo", "/state/octo")
        self.assertTrue(plan["config"]["DisableMoonrakerConfigFileWrites"])
        for paths in (("/owned", "/owned/state"), ("/owned/../other", "/state")):
            with self.assertRaises(ValueError):
                companions.launch_plan("mobileraker", *paths)


class BackupLifecycleTests(unittest.TestCase):
    def test_exact_owned_service_profile_and_restore(self):
        original = service.FEATURE_ID
        with service.feature_profile("github-backup"):
            resources = set(service.procd_resource_paths(True))
            self.assertEqual(resources, set(core.PROCD_FEATURE_RESOURCES["github-backup"]))
            definition = service.procd_init_bytes().decode()
            self.assertIn("--supervise-github-backup", definition)
            self.assertNotIn("--supervise-fluidd", definition)
        self.assertEqual(service.FEATURE_ID, original)


class FakeGitHub(github.GitHub):
    def __init__(self, private=True):
        self.private = private
        self.writes = []
        self.existing = None
        self.repo = "owner/private"

    def request(self, method, suffix, data=None, missing=False):
        if method != "GET":
            self.writes.append((method, suffix, data))
            return {"sha": "d" * 40}
        if suffix == "":
            return {"private": self.private, "visibility": "private" if self.private else "public",
                    "full_name": self.repo, "permissions": {"push": True}, "default_branch": "main"}
        if suffix == "@user":
            return {"login": "owner"}
        if suffix.startswith("/git/ref/"):
            return {"object": {"sha": "a" * 40}}
        if suffix.startswith("/git/commits/"):
            return {"tree": {"sha": "b" * 40}}
        if suffix.startswith("/contents/"):
            return ({"type": "file", "encoding": "base64",
                     "content": base64.b64encode(github.canonical(self.existing)).decode()}
                    if self.existing else None)
        raise AssertionError(suffix)


class GitHubTests(unittest.TestCase):
    def payload(self):
        return {"format": github.FORMAT, "files": {"printer.cfg": github.sanitize(
            "[printer]\nmax_velocity: 600\npassword: secret\n"
            "[gcode_macro SECRET]\ngcode:\n  M118 secret\n")}}

    def test_sanitization_and_url_boundaries(self):
        payload = self.payload()
        self.assertNotIn("secret", github.canonical(payload).decode().lower())
        self.assertEqual(github.repository("https://github.com/owner/private.git"), "owner/private")
        for url in ("https://user:token@github.com/a/b", "https://github.com/a/b?token=x",
                    "http://github.com/a/b", "https://github.com/a/b/other"):
            with self.assertRaises(ValueError):
                github.repository(url)
        with self.assertRaises(ValueError):
            github.validate_payload({"format": github.FORMAT, "files": {"printer.cfg": "password: abc"}})

    def test_private_guard_and_nonforce_update(self):
        public = FakeGitHub(False)
        with self.assertRaises(github.RemoteError):
            public.upload(self.payload())
        self.assertFalse(public.writes)
        private = FakeGitHub()
        self.assertEqual(private.upload(self.payload()), "uploaded")
        self.assertEqual(private.writes[-1][2]["force"], False)
        private.writes.clear()
        private.existing = self.payload()
        self.assertEqual(private.upload(self.payload()), "unchanged")
        self.assertFalse(private.writes)

    def test_token_never_accepted_in_url_or_as_classic_token(self):
        with self.assertRaises(ValueError):
            github.GitHub("https://github.com/owner/private", "ghp_not_a_fine_grained_token")
        with self.assertRaises(ValueError):
            github.settings({"url": "https://github.com/a/b", "interval_minutes": True,
                             "on_change": False})

    def test_real_request_builder_verifies_repository_without_leaking_token(self):
        class Opener:
            def open(self, request, timeout):
                self.request = request
                if request.full_url.endswith("/user"):
                    return io.BytesIO(b'{"login":"owner"}')
                return io.BytesIO(json.dumps({"private": True, "visibility": "private",
                    "full_name": "owner/private", "permissions": {"push": True},
                    "default_branch": "main"}).encode())
        opener = Opener()
        client = github.GitHub("https://github.com/owner/private", "github_pat_" + "x" * 30, opener)
        self.assertEqual(client.verify_private(), "main")
        self.assertEqual(opener.request.full_url, "https://api.github.com/user")
        self.assertNotIn("github_pat_", opener.request.full_url)
        self.assertEqual(opener.request.method, "GET")

    def test_snapshot_excludes_secrets_and_unsupported_files(self):
        with tempfile.TemporaryFile() as stream:
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr("config/printer.cfg", "[printer]\nmax_velocity: 600\n"
                                 "[gcode_macro test]\ngcode: M118 secret\n")
                archive.writestr("config/secrets.cfg", "token: secret")
            stream.seek(0)
            payload = github.snapshot_payload(stream)
        self.assertEqual(set(payload["files"]), {"printer.cfg"})
        self.assertNotIn("secret", github.canonical(payload).decode())

    def test_visibility_change_stops_before_next_write(self):
        client = FakeGitHub()
        original = client.request
        def request(method, suffix, data=None, missing=False):
            result = original(method, suffix, data, missing)
            if method == "POST":
                client.private = False
            return result
        client.request = request
        with self.assertRaises(github.RemoteError):
            client.upload(self.payload())
        self.assertEqual(len(client.writes), 1)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() == 0
                         and shutil.which("git"), "requires root Linux and Git")
    def test_sanitized_local_history_skips_unchanged_and_never_commits_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            source = root / "config"
            source.mkdir()
            config = source / "printer.cfg"
            config.write_text("[printer]\nmax_velocity: 600\npassword: secret\n")
            def transform(path, stage):
                return github._snapshot_archive(github.snapshot_payload(path),
                    os.path.join(stage, "sanitized.zip"), backup._canonical)
            def snapshot():
                return git.create_git_backup(str(root), str(source), backup, os.rename,
                    snapshot_transform=transform, skip_unchanged=True, directory=git.GITHUB_DIRECTORY)
            first = pathlib.Path(snapshot())
            config.write_text("[printer]\nmax_velocity: 600\npassword: other-secret\n")
            self.assertIsNone(snapshot())
            self.assertEqual(len(git.github_history(str(root))), 1)
            result = subprocess.check_output(["git", "bundle", "list-heads", str(first / "history.bundle")])
            self.assertIn(b"refs/heads/config-history", result)
            repo = root / "check.git"
            subprocess.run(["git", "clone", "--bare", "--quiet", str(first / "history.bundle"), str(repo)],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            content = subprocess.check_output(["git", "--git-dir", str(repo), "show",
                                                "config-history:config/printer.cfg"])
            self.assertIn(b"max_velocity: 600", content)
            self.assertNotIn(b"secret", content)


if __name__ == "__main__":
    unittest.main()

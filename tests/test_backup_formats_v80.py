import base64
import hashlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
import zipfile


def module(name):
    spec = importlib.util.spec_from_file_location(name, "scripts/stock-first-" + name + ".py")
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


formats = module("backup-formats")
backup = module("config-backup")
github = module("github-backup")


class MemoryGitHub(github.GitHub):
    def __init__(self):
        self.repo = "owner/private"
        self.private = True
        self.blobs, self.commits, self.trees = {}, {}, {}
        self.head = "a" * 40
        self.commits[self.head] = "b" * 40
        self.trees["b" * 40] = {}
        self.writes = []
        self.conflict = False

    def request(self, method, suffix, data=None, missing=False):
        if method == "GET":
            if suffix == "":
                return {"private": self.private, "visibility": "private" if self.private else "public",
                        "full_name": self.repo, "permissions": {"push": True}, "default_branch": "main"}
            if suffix == "@user":
                return {"login": "owner"}
            if suffix.startswith("/git/ref/"):
                return {"object": {"sha": self.head}}
            if suffix.startswith("/git/commits/"):
                return {"tree": {"sha": self.commits[suffix.rsplit("/", 1)[1]]}}
            if suffix.startswith("/git/trees/"):
                sha = suffix.split("/")[-1].split("?")[0]
                return {"truncated": False, "tree": list(self.trees[sha].values())}
            if suffix.startswith("/git/blobs/"):
                return {"encoding": "base64", "content": base64.b64encode(
                    self.blobs[suffix.rsplit("/", 1)[1]]).decode()}
            raise AssertionError(suffix)
        self.writes.append((method, suffix))
        if suffix == "/git/blobs":
            content = base64.b64decode(data["content"])
            sha = formats.git_blob(content)
            self.blobs[sha] = content
            return {"sha": sha}
        if suffix == "/git/trees":
            tree = dict(self.trees[data["base_tree"]])
            for item in data["tree"]:
                if item["sha"] is None:
                    tree.pop(item["path"], None)
                else:
                    tree[item["path"]] = dict(item)
            sha = hashlib.sha1(json.dumps(tree, sort_keys=True).encode()).hexdigest()
            self.trees[sha] = tree
            return {"sha": sha}
        if suffix == "/git/commits":
            sha = hashlib.sha1(json.dumps(data, sort_keys=True).encode()).hexdigest()
            self.commits[sha] = data["tree"]
            return {"sha": sha}
        if method == "PATCH":
            assert data["force"] is False
            if self.conflict:
                raise github.RemoteError("Concurrent change")
            self.head = data["sha"]
            return {}
        raise AssertionError(suffix)


class BackupFormatTests(unittest.TestCase):
    def test_selection_and_secret_screening(self):
        for path, data in (("secrets.cfg", b"hi"), ("../printer.cfg", b"hi"),
                           ("config.json", b'{"api_key": "abc"}'),
                           ("macro.cfg", b"variable_password: abc"),
                           ("config.cfg", b"-----BEGIN OPENSSH PRIVATE KEY-----"),
                           ("bad.cfg", b"\x00")):
            self.assertIsNotNone(formats.inspect_text(path, data))
        files = {"printer.cfg": b"[printer]\nmax_velocity: 600\n",
                 "macros/clean.cfg": b"[gcode_macro CLEAN]\ngcode: G1 X1\n"}
        self.assertEqual(formats.select_files(files, ["macros/clean.cfg"]), {
            "macros/clean.cfg": files["macros/clean.cfg"]})
        with self.assertRaises(ValueError):
            formats.select_files(files, ["missing.cfg"])
        secret = {"secrets.cfg": b"wifi_password: example\n"}
        self.assertIsNotNone(formats.inspect_text("secrets.cfg", secret["secrets.cfg"]))
        self.assertIsNone(formats.inspect_recovery_text("secrets.cfg", secret["secrets.cfg"]))
        encrypted_archive = formats.recovery_archive(secret, backup, encrypted=True)
        self.assertEqual(formats.archive_files(encrypted_archive, backup), secret)
        self.assertIsNotNone(formats.inspect_recovery_text("config.cfg", b"github_token: ghp_example"))
        self.assertIsNotNone(formats.inspect_recovery_text("config.cfg", b"-----BEGIN OPENSSH PRIVATE KEY-----"))
        data = formats.recovery_archive(files, backup)
        self.assertEqual(formats.archive_files(data, backup), files)
        self.assertEqual(data, formats.recovery_archive(files, backup))
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("manifest.json", "{}")
        with self.assertRaises(ValueError):
            formats.archive_files(bad.getvalue(), backup)

    def test_remote_history_conflict_and_visibility(self):
        client = MemoryGitHub()
        first = {"printer.cfg": b"[printer]\nmax_velocity: 600\n",
                 "macros/test.cfg": b"[gcode_macro TEST]\ngcode: M117 hi\n"}
        self.assertEqual(client.sync_files("readable", first, formats), "uploaded")
        first_head = client.head
        self.assertEqual(client.read_v2("readable", first_head, formats), first)
        client.writes.clear()
        self.assertEqual(client.sync_files("readable", first, formats), "unchanged")
        self.assertFalse(client.writes)
        client.private = False
        with self.assertRaises(github.RemoteError):
            client.sync_files("readable", first, formats)
        self.assertFalse(client.writes)
        client.private = True
        client.conflict = True
        with self.assertRaises(github.RemoteError):
            client.sync_files("readable", {"printer.cfg": b"changed"}, formats)
        self.assertEqual(client.head, first_head)
        self.assertEqual(client.read_v2("readable", first_head, formats), first)

    def test_remote_refuses_unrelated_path(self):
        client = MemoryGitHub()
        path = github.V2_PATHS["readable"] + "/files/printer.cfg"
        client.trees["b" * 40][path] = {"path": path, "type": "blob", "mode": "100644", "sha": "c" * 40}
        with self.assertRaises(github.RemoteError):
            client.sync_files("readable", {"printer.cfg": b"safe"}, formats)
        self.assertFalse(client.writes)

    @unittest.skipUnless(os.environ.get("STOCK_FIRST_TEST_AGE"), "optional local age interoperability")
    def test_age_interoperability(self):
        age = os.environ["STOCK_FIRST_TEST_AGE"]
        keygen = os.path.join(os.path.dirname(age), "age-keygen")
        import subprocess
        with tempfile.TemporaryDirectory() as temp:
            identity = os.path.join(temp, "identity")
            subprocess.run([keygen, "-pq=false", "-o", identity], check=True, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            os.chmod(identity, 0o600)
            recipient = subprocess.check_output([keygen, "-y", identity]).decode().strip()
            files = {"printer.cfg": b"[printer]\nmax_velocity: 600\n"}
            archive = formats.recovery_archive(files, backup)
            ciphertext = formats.encrypt(archive, recipient, age)
            self.assertNotIn(b"max_velocity", ciphertext)
            self.assertEqual(formats.archive_files(formats.decrypt(ciphertext, identity, age), backup), files)
            tampered = ciphertext[:-1] + bytes([ciphertext[-1] ^ 1])
            with self.assertRaises(ValueError):
                formats.decrypt(tampered, identity, age)


if __name__ == "__main__":
    unittest.main()


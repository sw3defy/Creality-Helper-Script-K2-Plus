#!/usr/bin/env python3
"""Offline tests: preserve original camera JS when replacing web UI assets."""
import importlib.util
import hashlib
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

script = Path(__file__).resolve().parents[1] / "scripts" / "web_ui_release.py"
spec = importlib.util.spec_from_file_location("web_ui_release", script)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    original = root / "original.html"
    stage = root / "stage.html"
    assert module.has_camera_customization(original) is False
    for name in ("enableCamera", "enableMainsailCams"):
        camera_script = "<script>function " + name + "() { return true; }</script>"
        original.write_text("<html><body>old" + camera_script + "</body></html>")
        stage.write_text("<html><body>new</body></html>")
        before = original.read_bytes()
        assert module.has_camera_customization(original)
        assert module.preserve_camera_scripts(original, stage)
        assert original.read_bytes() == before
        assert camera_script in stage.read_text()
        assert "new" in stage.read_text()
        assert stage.read_text().count(camera_script) == 1
    original.write_text("<html><body>plain</body></html>")
    stage.write_text("<html><body>new</body></html>")
    assert module.preserve_camera_scripts(original, stage) is False
    assert stage.read_text() == "<html><body>new</body></html>"
    original.write_text("<html><body><script>function enableCamera() {}</script></body></html>")
    stage.write_text("<html><body>no closing body</html>")
    try:
        module.preserve_camera_scripts(original, stage)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Missing closing body should fail closed")
    original.write_text("<html><body><script>function enableCamera() {}</script></body></html>")
    stage.write_text("<html><body><script>function enableCamera() {}</script></body></html>")
    try:
        module.preserve_camera_scripts(original, stage)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Existing staged camera function must not be duplicated")
    original.write_text("<html><body>go2rtc_keepalive</body></html>")
    try:
        module.extract_camera_scripts(original)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Unrecognized legacy camera injection must be reviewed")
    original.write_text("<html><body><script>function enableCamera() {}</script>"
                        "<script>function enableCamera() {}</script></body></html>")
    try:
        module.extract_camera_scripts(original)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Duplicate camera scripts must not be transplanted")
    original.write_text("<html><body><script>function enableCamera() {}</script>"
                        "go2rtc_keepalive</body></html>")
    try:
        module.extract_camera_scripts(original)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Mixed camera generations must not be transplanted")
    original.unlink()
    original.symlink_to(root / "missing.html")
    try:
        module.extract_camera_scripts(original)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Symlinked index must be rejected")
with tempfile.TemporaryDirectory() as directory:
    archive = Path(directory) / "release.zip"

    def check_zip(entries, expected_failure=False):
        with zipfile.ZipFile(archive, "w") as z:
            for name, payload in entries:
                z.writestr(name, payload)
        if expected_failure:
            try:
                module.validate_release_archive(archive)
            except RuntimeError:
                pass
            else:
                raise AssertionError("Unsafe ZIP entry accepted: " + repr(entries))
        else:
            assert len(module.validate_release_archive(archive)) == len(entries)

    check_zip([("index.html", "<html></html>"), ("assets/app.js", "ok")])
    check_zip([("../index.html", "bad"), ("index.html", "ok")], True)
    check_zip([("index.html", "ok"), ("index.html", "duplicate")], True)
    check_zip([("assets/app.js", "no index")], True)
    check_zip([("index.html", "ok"), ("assets" + chr(92) + "escape.js", "bad")], True)
    check_zip([("index.html", "ok"), ("assets", "file"), ("assets/app.js", "nested")], True)
    check_zip([("index.html/", "not a file")], True)
    check_zip([("index.html", "ok"), ("assets\\\\escape.js", "bad")], True)
    check_zip([("index.html", "ok"), ("assets//ambiguous.js", "bad")], True)
    check_zip([("index.html", "ok"), ("assets/./ambiguous.js", "bad")], True)
    check_zip([("index.html", "ok"), ("C:/absolute.js", "bad")], True)
    link = zipfile.ZipInfo("assets/symlink")
    link.create_system = 3
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    check_zip([("index.html", "ok"), (link, "../outside")], True)

    check_zip([("index.html", "ok")])
    approved = hashlib.sha256(archive.read_bytes()).hexdigest()
    module.verify_archive_digest(archive, approved)
    archive.write_bytes(archive.read_bytes() + b"modified")
    try:
        module.verify_archive_digest(archive, approved)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Tampered pinned archive must be refused")

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    target = root / "fluidd"
    stage = root / "staged"
    backup = root / "fluidd.previous-helper"
    target.mkdir()
    stage.mkdir()
    (target / "index.html").write_text("old camera")
    (stage / "index.html").write_text("new camera")
    assert module.promote_staged_ui(stage, target, backup)
    assert (target / "index.html").read_text() == "new camera"
    assert (backup / "index.html").read_text() == "old camera"
    retry = root / "retry"
    retry.mkdir()
    try:
        module.promote_staged_ui(retry, target, backup)
    except RuntimeError:
        pass
    else:
        raise AssertionError("Existing rollback backup must block overwrite")
    assert (backup / "index.html").read_text() == "old camera"

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    target = root / "mainsail"
    missing_stage = root / "missing-stage"
    backup = root / "mainsail.previous-helper"
    target.mkdir()
    (target / "index.html").write_text("working camera")
    try:
        module.promote_staged_ui(missing_stage, target, backup)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("Missing stage must fail")
    assert (target / "index.html").read_text() == "working camera"
    assert not backup.exists(), "Original must be restored to active directory"

with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    target, stage, backup = (root / name for name in ("active", "staged", "previous"))
    target.mkdir()
    stage.mkdir()
    (target / "index.html").write_text("original camera")
    (stage / "index.html").write_text("candidate camera")
    rename = Path.rename
    def failed_publish(source, destination):
        if source == stage:
            raise OSError("injected publication failure")
        return rename(source, destination)
    with patch.object(Path, "rename", failed_publish):
        try:
            module.promote_staged_ui(stage, target, backup)
        except OSError:
            pass
        else:
            raise AssertionError("Injected publication failure must propagate")
    assert (target / "index.html").read_text() == "original camera"
    assert not backup.exists()

    def interrupted_publish(source, destination):
        if source == stage:
            target.mkdir()
            raise OSError("injected publication failure")
        return rename(source, destination)
    with patch.object(Path, "rename", interrupted_publish):
        try:
            module.promote_staged_ui(stage, target, backup)
        except RuntimeError as error:
            assert "Unexpected UI appeared" in str(error)
        else:
            raise AssertionError("Concurrent target creation must block automatic rollback")
    assert target.is_dir() and not list(target.iterdir())
    assert (backup / "index.html").read_text() == "original camera"
    assert (stage / "index.html").read_text() == "candidate camera"

print("PASS: offline camera JS preserved exactly; original UI unchanged")


class CameraBytePreservation(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name)
        self.original = root / "active-index.html"
        self.staged = root / "staged-index.html"
        self.staged_html = b"<HTML><BODY>candidate</BODY></HTML>"
        self.staged.write_bytes(self.staged_html)

    def test_active_mainsail_python_route_refuses_without_io(self):
        with patch.object(sys, "argv", [str(script), "mainsail"]), \
             patch.object(module, "Path", side_effect=AssertionError("resolved UI path")), \
             patch("urllib.request.urlopen", side_effect=AssertionError("attempted network")):
            with self.assertRaisesRegex(RuntimeError, "Mainsail option 3 is blocked"):
                module.main()
        result = subprocess.run([sys.executable, "-B", str(script), "mainsail"],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("Mainsail option 3 is blocked", result.stderr)

    def preserve(self, block):
        served = b"<html><body>active" + block + b"</body></html>"
        self.original.write_bytes(served)
        self.assertTrue(module.preserve_camera_scripts(self.original, self.staged))
        self.assertEqual(self.original.read_bytes(), served)
        return self.staged.read_bytes()

    def test_multiline_utf8_blocks_survive_byte_for_byte(self):
        for name in ("enableCamera", "enableMainsailCams"):
            with self.subTest(name=name):
                self.staged.write_bytes(self.staged_html)
                block = ('<SCRIPT type="text/javascript">\n'
                         f'  function {name} () {{ return "Kamera Å"; }}  \n'
                         '</SCRIPT>').encode("utf-8")
                self.assertEqual(self.preserve(block),
                                 b"<HTML><BODY>candidate" + block + b"\n</BODY></HTML>")

    def test_contiguous_legacy_block_survives_byte_for_byte(self):
        block = (b'<iframe id="go2rtc_keepalive"></iframe><script>\n'
                 b'var cameraReady; function enableCamera() {}\n'
                 b'function checkAndReload() {fetch("/go2rtc/api/streams");}\n</script>')
        self.assertEqual(self.preserve(block),
                         b"<HTML><BODY>candidate" + block + b"\n</BODY></HTML>")

    def test_ambiguous_legacy_block_leaves_both_indexes_unchanged(self):
        served = (b'<iframe id="go2rtc_keepalive"></iframe>\n<script>\n'
                  b'var cameraReady; function enableCamera() {}\n'
                  b'function checkAndReload() {fetch("/go2rtc/api/streams");}\n</script>')
        self.original.write_bytes(served)
        with self.assertRaisesRegex(RuntimeError, "not contiguous"):
            module.preserve_camera_scripts(self.original, self.staged)
        self.assertEqual(self.original.read_bytes(), served)
        self.assertEqual(self.staged.read_bytes(), self.staged_html)

    def test_crlf_camera_block_survives_byte_for_byte(self):
        block = b"<script>\r\nfunction enableCamera() {}\r\n</script>"
        self.staged.write_bytes(b"<HTML>\r\n<BODY>candidate</BODY></HTML>")
        self.assertEqual(self.preserve(block),
                         b"<HTML>\r\n<BODY>candidate" + block + b"\n</BODY></HTML>")

    def test_invalid_utf8_camera_block_is_refused(self):
        served = b"<script>function enableCamera() { /* \xff */ }</script>"
        self.original.write_bytes(served)
        with self.assertRaises((RuntimeError, UnicodeError)):
            module.preserve_camera_scripts(self.original, self.staged)
        self.assertEqual(self.original.read_bytes(), served)
        self.assertEqual(self.staged.read_bytes(), self.staged_html)

    def test_invalid_utf8_candidate_leaves_source_and_candidate_unchanged(self):
        served = b"<script>function enableCamera() {}</script>"
        staged = b"<body>\xff</body>"
        self.original.write_bytes(served)
        self.staged.write_bytes(staged)
        with self.assertRaisesRegex(RuntimeError, "non-UTF-8"):
            module.preserve_camera_scripts(self.original, self.staged)
        self.assertEqual(self.original.read_bytes(), served)
        self.assertEqual(self.staged.read_bytes(), staged)


if __name__ == "__main__":
    unittest.main(verbosity=2)

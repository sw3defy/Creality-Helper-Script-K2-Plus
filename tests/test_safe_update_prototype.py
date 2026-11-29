"""Offline allowlist and rollback concept. No production Option 29 entrypoint."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from moonraker_activation import activate
from moonraker_transaction import snapshot


def apply_fixture(root, component, artifact, approved_digest, verify):
    allowlist = {"fixture-addon": "addon.txt"}
    if component not in allowlist:
        raise RuntimeError("Component is not allowlisted")
    if hashlib.sha256(artifact).hexdigest() != approved_digest:
        raise RuntimeError("Artifact does not match the approved pin")
    if any((root / "backups").glob("*/PENDING")):
        raise RuntimeError("Outstanding update journal")
    target = root / allowlist[component]
    _, stamp = snapshot(target)
    return activate(root / "backups", [(target, artifact)], lambda: None, lambda: None,
                    verify, lambda: None, sources={target: stamp})


class SafeUpdatePrototype(unittest.TestCase):
    def test_approved_fixture_and_rejected_core_or_tampered_artifact(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            addon = root / "addon.txt"
            addon.write_bytes(b"original")
            artifact = b"approved"
            pin = hashlib.sha256(artifact).hexdigest()
            for component, candidate in (("moonraker", artifact), ("fixture-addon", b"tampered")):
                with self.assertRaises(RuntimeError):
                    apply_fixture(root, component, candidate, pin, lambda: None)
            self.assertFalse((root / "backups").exists())
            def fail():
                raise RuntimeError("synthetic verification failure")
            with self.assertRaisesRegex(RuntimeError, "synthetic verification failure"):
                apply_fixture(root, "fixture-addon", artifact, pin, fail)
            self.assertEqual(addon.read_bytes(), b"original")
            journal = apply_fixture(root, "fixture-addon", artifact, pin, lambda: None)
            self.assertEqual(addon.read_bytes(), artifact)
            self.assertTrue((journal / "COMMITTED").is_file())
            self.assertEqual((journal / "0.original").read_bytes(), b"original")
            (journal / "PENDING").touch()
            with self.assertRaisesRegex(RuntimeError, "Outstanding update journal"):
                apply_fixture(root, "fixture-addon", artifact, pin, lambda: None)


if __name__ == "__main__":
    unittest.main(verbosity=2)

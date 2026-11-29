"""Exercise the Mainsail publication prototype on disposable Linux directories."""
import errno
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mainsail_transaction_fixture import MainsailFixtureTransaction, move_without_clobber


class Interrupted(BaseException):
    pass


class MainsailTransaction(unittest.TestCase):
    original = b'<body>original<script>function enableMainsailCams(){}</script></body>'
    candidate = b'<body>candidate<script>function enableMainsailCams(){}</script></body>'

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.tx = MainsailFixtureTransaction(self.root)
        self.put(self.tx.target, self.original)
        self.put(self.tx.stage, self.candidate)

    def put(self, folder, data):
        folder.mkdir()
        (folder / "index.html").write_bytes(data)
        (folder / "index.html").chmod(0o640)

    def check(self, folder, expected):
        self.assertEqual((folder / "index.html").read_bytes(), expected)
        self.assertEqual((folder / "index.html").stat().st_mode & 0o777, 0o640)

    def fail_candidate_http(self):
        self.check(self.tx.target, self.candidate)
        raise HTTPError("http://fixture.invalid/", 503, "fixture health failure", {}, None)

    def healthy_original(self):
        self.check(self.tx.target, self.original)

    def test_success_keeps_original_backup_and_commits(self):
        self.tx.commit(lambda: self.check(self.tx.target, self.candidate), self.healthy_original)
        self.check(self.tx.backup, self.original)
        self.assertTrue((self.tx.journal / "COMMITTED").is_file())
        self.assertFalse(self.tx.evidence.exists())

    def test_postpublication_http_failure_restores_and_retains_evidence(self):
        with self.assertRaises(HTTPError):
            self.tx.commit(self.fail_candidate_http, self.healthy_original)
        self.healthy_original()
        self.check(self.tx.evidence, self.candidate)
        self.assertTrue((self.tx.journal / "ROLLED_BACK").is_file())

    def test_independent_replacement_preserves_every_tree(self):
        detached = self.root / "independently-moved-candidate"
        def replace():
            self.tx.target.rename(detached)
            self.put(self.tx.target, b"independent")
            raise RuntimeError("health failure")
        with self.assertRaisesRegex(RuntimeError, "Ambiguous ownership"):
            self.tx.commit(replace, self.healthy_original)
        self.check(self.tx.target, b"independent")
        self.check(detached, self.candidate)
        self.check(self.tx.backup, self.original)
        self.assertFalse(self.tx.evidence.exists())

    def test_independent_in_place_edit_preserves_active_tree(self):
        def edit():
            (self.tx.target / "index.html").write_bytes(b"independent edit")
            raise RuntimeError("health failure")
        with self.assertRaisesRegex(RuntimeError, "Ambiguous ownership"):
            self.tx.commit(edit, self.healthy_original)
        self.check(self.tx.target, b"independent edit")
        self.check(self.tx.backup, self.original)
        self.assertFalse((self.tx.journal / "ROLLED_BACK").exists())

    def test_changed_backup_refuses_before_moving_candidate(self):
        def edit():
            (self.tx.backup / "index.html").write_bytes(b"independent backup")
            raise RuntimeError("health failure")
        with self.assertRaisesRegex(RuntimeError, "Ambiguous ownership"):
            self.tx.commit(edit, self.healthy_original)
        self.check(self.tx.target, self.candidate)
        self.check(self.tx.backup, b"independent backup")
        self.assertFalse(self.tx.evidence.exists())

    def test_failed_second_rollback_rename_keeps_both_for_retry(self):
        def fail_restore(source, destination):
            if source == self.tx.backup:
                raise OSError(errno.EIO, "injected restore rename failure")
            move_without_clobber(source, destination)
        self.tx.move = fail_restore
        with self.assertRaisesRegex(RuntimeError, "injected restore rename failure.*candidate-evidence"):
            self.tx.commit(self.fail_candidate_http, self.healthy_original)
        self.assertFalse(self.tx.target.exists())
        self.check(self.tx.backup, self.original)
        self.check(self.tx.evidence, self.candidate)
        MainsailFixtureTransaction(self.root).recover(self.healthy_original)
        self.healthy_original()
        self.check(self.tx.evidence, self.candidate)

    def test_restored_health_failure_keeps_original_and_evidence(self):
        def fail_original():
            self.healthy_original()
            raise RuntimeError("restored HTTP verification failed")
        with self.assertRaisesRegex(RuntimeError, "restored HTTP verification failed"):
            self.tx.commit(self.fail_candidate_http, fail_original)
        self.healthy_original()
        self.check(self.tx.evidence, self.candidate)
        self.assertFalse((self.tx.journal / "ROLLED_BACK").exists())
        MainsailFixtureTransaction(self.root).recover(self.healthy_original)
        self.assertTrue((self.tx.journal / "ROLLED_BACK").is_file())

    def test_interruption_after_publish_is_recoverable(self):
        def interrupt():
            raise Interrupted()
        with self.assertRaises(Interrupted):
            self.tx.commit(interrupt, self.healthy_original)
        self.check(self.tx.target, self.candidate)
        self.check(self.tx.backup, self.original)
        MainsailFixtureTransaction(self.root).recover(self.healthy_original)
        self.check(self.tx.evidence, self.candidate)

    def test_lock_contention_and_no_clobber_destination(self):
        with self.tx.locked():
            with self.assertRaises(BlockingIOError):
                MainsailFixtureTransaction(self.root).commit(lambda: None, self.healthy_original)
        def independent_target(source, destination):
            if source == self.tx.backup:
                self.put(destination, b"concurrent target")
            move_without_clobber(source, destination)
        self.tx.move = independent_target
        with self.assertRaisesRegex(RuntimeError, "File exists"):
            self.tx.commit(self.fail_candidate_http, self.healthy_original)
        self.check(self.tx.target, b"concurrent target")
        self.check(self.tx.backup, self.original)
        self.check(self.tx.evidence, self.candidate)


if __name__ == "__main__":
    unittest.main(verbosity=2)

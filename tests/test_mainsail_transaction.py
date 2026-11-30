"""Exercise the Mainsail publication prototype on disposable Linux directories."""
import errno
import json
import subprocess
import sys
import tempfile
import unittest
import os
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mainsail_transaction_fixture import MainsailFixtureTransaction, move_without_clobber
from mainsail_transaction_fixture import fingerprint_tree
from mainsail_transaction_fixture import sync_directory


PUBLICATION_WORKER = """
import os
import sys

tests, scripts, root, operation, argument = sys.argv[1:]
sys.path[:0] = [tests, scripts]
from mainsail_transaction_fixture import MainsailFixtureTransaction

def checkpoint(point):
    if point == argument:
        os._exit(73)

def candidate_health():
    if argument.startswith('ROLLED_BACK:'):
        raise RuntimeError('injected candidate health failure')

def original_health():
    assert b'>original<script>' in (tx.target / 'index.html').read_bytes()
    calls.append(True)

calls = []
tx = MainsailFixtureTransaction(root, checkpoint=checkpoint)
if operation == 'commit':
    tx.commit(candidate_health, original_health)
else:
    tx.recover(original_health)
    assert len(calls) == int(argument), calls
"""


class PublicationPersistence:
    """Project the namespace onto the last synced entries at simulated power loss.

    Tree contents start durable. Root renames preserve the original inodes.
    Each journal directory sync persists its destination entries independently
    of source removal in the root. Scratch creation may persist early.
    """

    def __init__(self, root, stop):
        self.stop = stop
        self.tx = MainsailFixtureTransaction(root, checkpoint=self.checkpoint, sync=self.sync)
        tx = self.tx
        self.trees = (tx.target, tx.stage, tx.backup, tx.evidence)
        self.journal_names = set()
        self.capture_root()

    def tree_names(self):
        return {path.stat().st_ino: path for path in self.trees if path.exists()}

    def capture_scratch(self):
        self.scratch = {path: path.read_bytes()
                        for path in self.tx.root.glob(".journal-write-*")}

    def capture_root(self):
        self.tree_entries = self.tree_names()
        self.has_journal = self.tx.journal.exists()
        self.capture_scratch()

    def sync(self, directory):
        sync_directory(directory)
        if directory == self.tx.root:
            self.capture_root()
        elif directory == self.tx.journal:
            self.journal_names = {path.name for path in directory.iterdir()}
        else:
            raise AssertionError(directory)

    def checkpoint(self, point):
        if point.endswith(":before-publish"):
            # Model writeback persisting scratch creation ahead of the rename.
            self.capture_scratch()
        if point != self.stop:
            return
        tx = self.tx
        live = self.tree_names()
        if live != self.tree_entries:
            with tempfile.TemporaryDirectory(dir=tx.root) as folder:
                for inode, path in live.items():
                    path.rename(Path(folder) / str(inode))
                for inode, path in self.tree_entries.items():
                    (Path(folder) / str(inode)).rename(path)
        for path in tx.journal.iterdir():
            if path.name not in self.journal_names:
                path.unlink()
        if not self.has_journal:
            tx.journal.rmdir()
        for path in tx.root.glob(".journal-write-*"):
            if path not in self.scratch:
                path.unlink()
        for path, data in self.scratch.items():
            if not path.exists():
                path.write_bytes(data)
        os._exit(73)

    def commit(self):
        def candidate_health():
            if self.stop.startswith("ROLLED_BACK:"):
                raise RuntimeError("injected candidate health failure")

        def original_health():
            assert b">original<script>" in (self.tx.target / "index.html").read_bytes()

        self.tx.commit(candidate_health, original_health)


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


    def run_publication_worker(self, root, operation, argument, status):
        tests = Path(__file__).resolve().parent
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-c", PUBLICATION_WORKER, str(tests),
             str(tests.parent / "scripts"), str(root), operation, argument],
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, status, result.stderr)

    def test_publication_durability_boundaries_recover_in_fresh_processes(self):
        initial = "initial"
        backed_up = "backed up"
        published = "published"
        restored = "restored"
        journal_write = ("before-write", "before-publish", "before-directory-sync", "after-directory-sync")
        directory_move = ("before-rename", "after-rename", "after-directory-sync")
        cases = [
            ("journal:" + boundary, initial, None)
            for boundary in ("before-directory-sync", "after-directory-sync")
        ]
        cases.extend(("manifest.json:" + boundary, initial, marker)
                     for boundary, marker in zip(journal_write, (None, None, "open", "open")))
        cases.extend(("backup:" + boundary, layout, "open")
                     for boundary, layout in zip(directory_move, (initial, backed_up, backed_up)))
        cases.extend(("publish:" + boundary, layout, "open")
                     for boundary, layout in zip(directory_move, (backed_up, published, published)))
        for marker, layout in (("COMMITTED", published), ("ROLLED_BACK", restored)):
            cases.extend((marker + ":" + boundary, layout, journal_state)
                         for boundary, journal_state in zip(journal_write, ("open", "open", marker, marker)))

        for point, layout, journal_state in cases:
            with self.subTest(point=point), tempfile.TemporaryDirectory() as folder:
                tx = MainsailFixtureTransaction(folder)
                self.put(tx.target, self.original)
                self.put(tx.stage, self.candidate)
                original, candidate, _, _ = tx.state()
                layouts = {
                    initial: (original, candidate, None, None),
                    backed_up: (None, candidate, original, None),
                    published: (candidate, None, original, None),
                    restored: (original, None, None, candidate),
                }
                manifest = tx.journal / "manifest.json"
                self.run_publication_worker(tx.root, "commit", point, 73)
                self.assertEqual(tx.state(), layouts[layout])
                prior = tx.backup if layout in (backed_up, published) else tx.target
                self.check(prior, self.original)
                self.assertEqual(fingerprint_tree(prior), original)

                def check_journal(state):
                    expected = set() if state is None else {"manifest.json"}
                    if state not in (None, "open"):
                        expected.add(state)
                        self.assertEqual((tx.journal / state).read_bytes(), b"verified\n")
                    self.assertEqual({path.name for path in tx.journal.iterdir()}, expected)
                    if state is not None:
                        self.assertEqual(json.loads(manifest.read_bytes()),
                                         {"original": original, "candidate": candidate})

                check_journal(journal_state)
                self.run_publication_worker(tx.root, "recover", str(int(journal_state == "open")), 0)
                final_journal = "ROLLED_BACK" if journal_state == "open" else journal_state
                final_layout = layout
                if journal_state == "open":
                    final_layout = restored if layout in (published, restored) else initial
                self.assertEqual(tx.state(), layouts[final_layout])
                check_journal(final_journal)
                journal_inodes = {path.name: path.stat().st_ino for path in tx.journal.iterdir()}
                self.run_publication_worker(tx.root, "recover", "0", 0)
                self.assertEqual(tx.state(), layouts[final_layout])
                check_journal(final_journal)
                self.assertEqual({path.name: path.stat().st_ino for path in tx.journal.iterdir()}, journal_inodes)


    def test_recovery_refuses_terminal_marker_with_changed_backup(self):
        self.tx.commit(lambda: self.check(self.tx.target, self.candidate), self.healthy_original)
        (self.tx.backup / "index.html").write_bytes(b"independent backup")
        original_state = self.tx.state()
        marker = self.tx.journal / "COMMITTED"
        with self.assertRaisesRegex(RuntimeError, "Terminal journal does not match verified layout"):
            self.tx.recover(lambda: self.fail("unexpected recovery health check"))
        self.assertEqual(self.tx.state(), original_state)
        self.assertEqual(marker.read_bytes(), b"verified\n")


    def test_power_loss_discards_unsynced_publication_entries(self):
        cases = [
            ("journal:before-directory-sync", "initial", "absent"),
            ("journal:after-directory-sync", "initial", "empty"),
        ]
        writes = ("before-write", "before-publish", "before-directory-sync",
                  "after-journal-sync", "after-directory-sync")
        for name, layout, pending, durable in (
            ("manifest.json", "initial", "empty", "open"),
            ("COMMITTED", "published", "open", "COMMITTED"),
            ("ROLLED_BACK", "restored", "open", "ROLLED_BACK"),
        ):
            cases.extend((name + ":" + boundary, layout, journal)
                         for boundary, journal in zip(writes, (pending,) * 3 + (durable,) * 2))
        for name, before, after in (
            ("backup", "initial", "backed-up"),
            ("publish", "backed-up", "published"),
        ):
            cases.extend((name + ":" + boundary, layout, "open")
                         for boundary, layout in (("before-rename", before),
                                                  ("after-rename", before),
                                                  ("after-directory-sync", after)))

        tests = Path(__file__).resolve().parent
        worker = ("import sys; sys.path.insert(0, sys.argv[1]); "
                  "from test_mainsail_transaction import PublicationPersistence; "
                  "PublicationPersistence(*sys.argv[2:]).commit()")
        for point, layout, journal in cases:
            with self.subTest(point=point), tempfile.TemporaryDirectory() as folder:
                tx = MainsailFixtureTransaction(folder)
                self.put(tx.target, self.original)
                self.put(tx.stage, self.candidate)
                original, candidate, _, _ = tx.state()
                layouts = {
                    "initial": (original, candidate, None, None),
                    "backed-up": (None, candidate, original, None),
                    "published": (candidate, None, original, None),
                    "restored": (original, None, None, candidate),
                }
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-c", worker, str(tests), folder, point],
                    capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(result.returncode, 73, result.stderr)
                self.assertEqual(tx.state(), layouts[layout])
                prior = tx.backup if layout in ("backed-up", "published") else tx.target
                self.check(prior, self.original)
                self.assertEqual(fingerprint_tree(prior), original)

                scratch = list(tx.root.glob(".journal-write-*"))
                name, boundary = point.split(":")
                survives = name != "journal" and boundary in (
                    "before-publish", "before-directory-sync", "after-journal-sync")
                self.assertEqual(len(scratch), int(survives))
                if survives:
                    data = scratch[0].read_bytes()
                    if name == "manifest.json":
                        self.assertEqual(json.loads(data), {"original": original, "candidate": candidate})
                    else:
                        self.assertEqual(data, b"verified\n")

                def check_journal(expected):
                    if expected == "absent":
                        self.assertFalse(tx.journal.exists())
                        return {}
                    entries = {path.name: path.stat().st_ino for path in tx.journal.iterdir()}
                    names = set()
                    if expected != "empty":
                        names.add("manifest.json")
                        self.assertEqual(json.loads((tx.journal / "manifest.json").read_bytes()),
                                         {"original": original, "candidate": candidate})
                    if expected in ("COMMITTED", "ROLLED_BACK"):
                        names.add(expected)
                        self.assertEqual((tx.journal / expected).read_bytes(), b"verified\n")
                    self.assertEqual(set(entries), names)
                    return entries

                check_journal(journal)
                self.run_publication_worker(tx.root, "recover", str(int(journal == "open")), 0)
                if journal == "open":
                    journal = "ROLLED_BACK"
                    layout = "restored" if layout in ("published", "restored") else "initial"
                self.assertEqual(tx.state(), layouts[layout])
                entries = check_journal(journal)
                self.run_publication_worker(tx.root, "recover", "0", 0)
                self.assertEqual(tx.state(), layouts[layout])
                self.assertEqual(check_journal(journal), entries)
                self.assertEqual(set(tx.root.glob(".journal-write-*")), set(scratch))
                if survives:
                    self.assertEqual(scratch[0].read_bytes(), data)


    def test_nested_trees_and_root_entry_are_durable_before_first_rename(self):
        def identity(info):
            return info.st_dev, info.st_ino

        required_order = []
        for tree in (self.tx.target, self.tx.stage):
            assets = tree / "assets"
            nested = assets / "nested"
            nested.mkdir(parents=True)
            asset = nested / "image.txt"
            asset.write_bytes(b"fixture asset")
            required_order.append((asset, nested, assets, tree, self.root, self.root.parent))
        original, candidate, _, _ = self.tx.state()
        synced = []
        fsync = os.fsync

        def observe_sync(fd):
            fsync(fd)
            synced.append(identity(os.fstat(fd)))

        def move(source, destination):
            self.assertEqual((source, destination), (self.tx.target, self.tx.backup))
            for paths in required_order:
                offset = 0
                for path in paths:
                    entry = identity(path.stat())
                    self.assertIn(entry, synced[offset:], f"Missing ordered sync for {path}")
                    offset = synced.index(entry, offset) + 1
                tree = paths[3]
                self.assertIn(identity((tree / "index.html").stat()),
                              synced[:synced.index(identity(tree.stat()))])
            manifest = self.tx.journal / "manifest.json"
            self.assertEqual(json.loads(manifest.read_bytes()),
                             {"original": original, "candidate": candidate})
            manifest_sync = synced.index(identity(manifest.stat()))
            self.assertIn(identity(self.tx.journal.stat()), synced[manifest_sync + 1:])
            move_without_clobber(source, destination)

        def interrupt(point):
            if point == "backup:after-rename":
                raise Interrupted()

        self.tx.move = move
        self.tx.checkpoint = interrupt
        with patch.object(os, "fsync", side_effect=observe_sync), self.assertRaises(Interrupted):
            self.tx.commit(lambda: self.fail("candidate reached health check"), self.healthy_original)

        self.assertEqual(self.tx.state(), (None, candidate, original, None))
        self.assertEqual({path.name for path in self.tx.journal.iterdir()}, {"manifest.json"})
        self.run_publication_worker(self.root, "recover", "1", 0)
        self.assertEqual(self.tx.state(), (original, candidate, None, None))
        marker = self.tx.journal / "ROLLED_BACK"
        marker_identity = identity(marker.stat())
        self.run_publication_worker(self.root, "recover", "0", 0)
        self.assertEqual(self.tx.state(), (original, candidate, None, None))
        self.assertEqual({path.name for path in self.tx.journal.iterdir()},
                         {"manifest.json", "ROLLED_BACK"})
        self.assertEqual(marker.read_bytes(), b"verified\n")
        self.assertEqual(identity(marker.stat()), marker_identity)


if __name__ == "__main__":
    unittest.main(verbosity=2)

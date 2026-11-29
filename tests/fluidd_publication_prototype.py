"""Test-only index-last transaction on disposable paths. Never used by menu code."""
import hashlib
import json
import os
from pathlib import Path

from moonraker_transaction import atomic_replace, snapshot, sync_directory


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


class Publication:
    def __init__(self, root, journal, asset_name, candidate_asset, candidate_index):
        self.root = Path(root)
        self.journal = Path(journal)
        if any(path.is_symlink() for path in (self.root, self.journal)):
            raise RuntimeError("Unexpected prototype path")
        if Path(asset_name).name != asset_name or asset_name in ("", ".", "..", "index.html"):
            raise RuntimeError("Invalid immutable asset name")
        self.index = self.root / "index.html"
        self.asset = self.root / asset_name
        self.candidate_asset = candidate_asset
        self.candidate_index = candidate_index
        self.manifest = self.journal / "manifest.json"
        self.backup = self.journal / "original-index"

    def prepare(self):
        if self.journal.exists() or self.asset.exists() or self.asset.is_symlink():
            raise RuntimeError("Existing journal or immutable asset collision")
        old, st = snapshot(self.index)
        self.journal.mkdir()
        sync_directory(self.journal.parent)
        atomic_replace(self.backup, old, create=True)
        entry = {"original": fingerprint(old), "index": fingerprint(self.candidate_index),
                 "asset": self.asset.name, "asset_hash": fingerprint(self.candidate_asset)}
        atomic_replace(self.manifest, json.dumps(entry).encode(), create=True)
        return st

    def publish(self, expected, after_asset=lambda: None):
        atomic_replace(self.asset, self.candidate_asset, create=True)
        # The owner may differ from the HTTP worker. Publish the readable mode
        # before swapping the index while the asset is still unreachable.
        with self.asset.open("rb") as file:
            os.fchmod(file.fileno(), 0o644)
            os.fsync(file.fileno())
        after_asset()
        atomic_replace(self.index, self.candidate_index, expected=expected)

    def rollback(self):
        entry = json.loads(snapshot(self.manifest)[0])
        original = snapshot(self.backup)[0]
        if entry != {"original": fingerprint(original), "index": fingerprint(self.candidate_index),
                     "asset": self.asset.name, "asset_hash": fingerprint(self.candidate_asset)}:
            raise RuntimeError("Unknown history or backup fingerprint mismatch")
        current, st = snapshot(self.index)
        if current not in (original, self.candidate_index):
            raise RuntimeError("Independent index edit")
        if self.asset.exists() or self.asset.is_symlink():
            if snapshot(self.asset)[0] != self.candidate_asset:
                raise RuntimeError("Independent immutable asset edit")
        elif current == self.candidate_index:
            raise RuntimeError("Published index has a missing asset")
        if current != original:
            atomic_replace(self.index, original, expected=st)

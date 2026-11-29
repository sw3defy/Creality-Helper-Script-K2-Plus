# Offline Mainsail transaction fixture

The implementation at `e8994f24f888aac455033e1a8169bc3c950d2b64` lives under `tests/`. The runtime mutation routes still refuse. It turns the earlier unsafe post-publication rollback into a disposable transaction with a persistent manifest, full tree identity, hashes and metadata, an exclusive cooperating lock, and no-clobber directory moves. It never recursively deletes evidence. The journal and original or candidate trees remain available after a failed verification or an ambiguous move.

The fixed regression runner and CI execute nine cases covering success, HTTP 503 after publication, independent target replacement, editing an active file or backup, failure of the second rollback move, failure of restored health, interruption, lock contention, and no-clobber when an independent target appears. Health checks are injected callbacks. No real Mainsail, camera service or printer is contacted.

The fixture assumes a private tree on one Linux filesystem and a trustworthy journal origin. It does not prevent uncooperative writers from racing between inspection and a move, prove atomic multi-directory publication, or establish power-loss behavior on the printer. The exact filesystem primitive, active health checks, exclusive maintenance access, durable recovery, metadata beyond the tested ownership/mode fields and partial rollout behavior require independent review. Keep Option 3 blocked.

For Fluidd, the restricted Docker namespace probe still returns `Operation not permitted`. Listing WSL distributions under existing local permissions also returned `Wsl/EnumerateDistros/Service/E_ACCESSDENIED`. No permissions were changed. The cross-device fixture remains useful and actual same-mount kernel overlay behavior remains unverified.

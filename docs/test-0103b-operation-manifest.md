# TEST 01.03B operation manifest

| Scope | Allowed operation and boundary |
|---|---|
| Current printer and Stock Reference Library | Read the live installed ownership and stock integrity state, the committed manifest, its history, and selected Moonraker, Klipper and native service files. Compare exact hashes against ROM and working snapshot. Retain the approved schema-3 bundle and existing capture byte for byte. |
| Candidate source | Use the pinned v0.11.0 archive and both reviewed patches. Keep all fixture state, sockets, logs and generated files in disposable local build directories. |
| ARMv7 Python and dependencies | Resolve an independently pinned hard-float runtime and inspect its ABI, dependencies and license files. Use local build environments and exact artifact checks. Changes to native Python, package manager or services are outside scope. |
| Printer diagnostic stage | If the runtime passes local provenance, structure and ABI checks, transfer only newly owned, hash-verified diagnostic files into a dedicated private UDISK directory. Run a bounded interpreter self-test with private writable state. No candidate process may connect to native Klipper, open its native database, take over discovery, bind a service port, or accept hardware commands. |
| Files and dependencies | Keep the candidate's metadata, database state, native configuration, authentication and history separate. Synthetic data only for local server behavior tests. |
| Feature publication | Menu option 02 stays locked. Any eventual feature installation needs exact owned paths, transaction locking, durable history and an independent recovery handler. No active service or feature registration is authorized by the diagnostic stage. |
| Cleanup | Only exact files proven created by this assignment are eligible for removal. Preserve existing helper, native files, references, archives, and unrelated resources. |

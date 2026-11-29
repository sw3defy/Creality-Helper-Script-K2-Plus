# Isolated offline regression runner

Run this fixed command from the Creality Helper Script repository root:

```text
docker run --rm --pull never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev --cap-drop ALL --security-opt no-new-privileges --user 65534:65534 --mount type=bind,source=.,target=/repo,readonly --workdir /tmp --entrypoint python sha256:0d2685a95705248af239cb1b6cdabdd2205a16a6f757fc9665f1755a8bc981aa -B /repo/tests/run_offline_regression.py
```

If Docker needs local approval, remember only the exact argument sequence above. The rule includes the pinned image, disabled networking, read-only mount and the fixed regression entrypoint. Do not use a rule for all Docker or PowerShell commands. The image must already exist locally. A missing image fails without a pull.

The runner checks for loopback-only networking and a read-only mount at `/repo`. It copies the inputs into disposable tmpfs and converts CRLF to LF in shell, Python, Markdown and JavaScript module inputs there. It reports shell and suite exit codes, explicit unittest skip and expected-failure counts, the checkout HEAD when available, and a SHA-256 of the sorted staged input manifest. The manifest hash describes the actual source used for the run, including working-tree changes. The checkout SHA alone does not establish a clean working tree. The runner returns nonzero if any check fails.

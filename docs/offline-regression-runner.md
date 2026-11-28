# Isolated offline regression runner

Run this fixed command from the Creality Helper Script repository root:

```text
docker run --rm --pull never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev --cap-drop ALL --security-opt no-new-privileges --user 65534:65534 --mount type=bind,source=.,target=/repo,readonly --workdir /tmp --entrypoint python sha256:0d2685a95705248af239cb1b6cdabdd2205a16a6f757fc9665f1755a8bc981aa -B /repo/tests/run_offline_regression.py
```

If Docker needs local approval, remember only the exact argument sequence above. The rule includes the pinned image, disabled networking, read-only mount and the fixed regression entrypoint. Do not use a rule for all Docker or PowerShell commands. The image must already exist locally. A missing image fails without a pull.

The runner checks that the container only sees loopback networking and that `/repo` is mounted read-only. It copies the inputs into a disposable tmpfs directory, normalizes shell line endings there, and runs the fixed suite list. It reports each exit status and returns nonzero if any check fails.

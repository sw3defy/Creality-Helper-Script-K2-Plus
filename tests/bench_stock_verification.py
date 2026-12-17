#!/usr/bin/env python3
"""Offline synthetic comparison. Run on Linux; never accepts a printer path.

The optional C prototype is benchmark-only and requires cc and OpenSSL 3.
It is not a production verifier or part of the installed package.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
import types

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
BASELINE = "4327e6a5d998e4258de7ef1e931d766dfb98689d"
CHECKER = "scripts/integrity/stock-integrity-check.py"


def load_checker(source, name):
    module = types.ModuleType(name)
    module.__file__ = str(ROOT / CHECKER)
    exec(compile(source, module.__file__, "exec"), module.__dict__)
    module._original_native_code_path = module._native_code_path
    return module


def fixture(root, number, scale):
    for i in range(number):
        extension = (".py", ".py", ".js", ".cfg", ".so", ".json", ".css")[i % 7]
        folder = root / ("group%02d" % (i % 37)) / ("nested" if i % 3 else "other")
        folder.mkdir(parents=True, exist_ok=True)
        size = (2048, 8192, 32768, 4096, 65536, 1024, 262144)[i % 7] * scale
        data = hashlib.sha256(str(i).encode()).digest()
        (folder / ("file%04d" % i + extension)).write_bytes(
            (data * (size // len(data) + 1))[:size])
    for i in range(20):
        (root / ("link%02d" % i)).symlink_to("group%02d" % i)


def map_native_paths(module, root):
    original = module._original_native_code_path
    module._native_code_path = lambda path: original(
        "/usr/share/klipper/klippy/" + os.path.relpath(path, root))


def python_passes(module, root, reference):
    start = time.perf_counter()
    cache = {}
    first = module._transaction_code_evidence(cache, reference, (1, 2))
    entries = {}
    module.collect(str(root), entries, code_evidence=first)
    first_time = time.perf_counter() - start
    cache.update(identity=(1, 2), files=first["next"])
    start = time.perf_counter()
    second = module._transaction_code_evidence(cache, reference, (1, 2))
    again = {}
    module.collect(str(root), again, code_evidence=second)
    second_time = time.perf_counter() - start
    assert entries == again == reference
    return (first_time, second_time), first["next"], second["reused"]


def native_passes(executable, module, root, reference):
    start = time.perf_counter()
    output = subprocess.run([executable, str(root)], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.split(b"\0")
    assert output[-1] == b"" and (len(output) - 1) % 3 == 0
    entries, next_files = {}, {}
    for index in range(0, len(output) - 1, 3):
        header, raw_path, target = output[index:index + 3]
        (kind, mode, uid, gid, dev, ino, fullmode, nlink, size,
         mtime, ctime, checksum) = header.decode("ascii").split()
        path = os.fsdecode(raw_path)
        entry = {"mode": int(mode), "uid": int(uid), "gid": int(gid),
                 "type": {"d": "directory", "f": "file",
                          "l": "symlink", "x": "unsupported"}[kind]}
        if kind == "f":
            entry["sha256"] = checksum
            identity = tuple(map(int, (dev, ino, fullmode, uid, gid, nlink,
                                       size, mtime, ctime)))
            if int(nlink) == 1 and module._native_code_path(path) and entry == reference.get(path):
                next_files[path] = (identity, checksum)
        elif kind == "l":
            entry["target"] = os.fsdecode(target)
        entries[path] = entry
    first_time = time.perf_counter() - start
    assert entries == reference
    # The prototype does not implement cache reuse. Use the existing checker
    # for the second pass with the verified descriptor identities it returned.
    start = time.perf_counter()
    cache = {"identity": (1, 2), "files": next_files}
    second = module._transaction_code_evidence(cache, reference, (1, 2))
    again = {}
    module.collect(str(root), again, code_evidence=second)
    second_time = time.perf_counter() - start
    assert again == reference
    return (first_time, second_time), next_files, second["reused"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--native-prototype", action="store_true")
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or not 1 <= args.runs <= 30:
        parser.error("Linux and 1–30 runs are required")
    old = subprocess.check_output(
        ["git", "-c", "safe.directory=" + str(ROOT), "-C", str(ROOT),
         "show", BASELINE + ":" + CHECKER], text=True)
    baseline = load_checker(old, "baseline_checker")
    current = load_checker((ROOT / CHECKER).read_text(encoding="utf-8"), "current_checker")
    with tempfile.TemporaryDirectory(prefix="stock-verification-bench-") as temporary:
        root = Path(temporary)
        executable = root / "inventory-prototype"
        if args.native_prototype:
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror",
                            str(ROOT / "tests/fixtures/stock_inventory_prototype.c"),
                            "-o", str(executable), "-l:libcrypto.so.3"], check=True)
        for label, number, scale in (("native-mixed", 865, 1),
                                     ("many-files", 1800, 1),
                                     ("large-files", 320, 8)):
            tree = root / label
            tree.mkdir()
            fixture(tree, number, scale)
            map_native_paths(baseline, tree)
            map_native_paths(current, tree)
            reference = {}
            baseline.collect(str(tree), reference)
            results = {"baseline": [], "current": []}
            if args.native_prototype:
                results["native-prototype"] = []
            expected = None
            for run in range(args.runs):
                order = list(results)
                if run % 2:
                    order.reverse()
                for name in order:
                    if name == "native-prototype":
                        measurement = native_passes(str(executable), baseline, tree, reference)
                    else:
                        measurement = python_passes(
                            baseline if name == "baseline" else current, tree, reference)
                    if expected is None:
                        expected = measurement[1:]
                    assert measurement[1:] == expected
                    results[name].append(measurement[0])
            print(label, json.dumps({
                name: [round(statistics.median(t[phase] for t in values), 6)
                       for phase in (0, 1)]
                for name, values in results.items()}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()

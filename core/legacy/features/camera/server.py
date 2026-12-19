#!/usr/bin/env python3
"""Standard Stock First procd entry point for the camera feature."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gateway


def load_distribution(feature_root):
    root, manifest, files, _settings = gateway.load_distribution(feature_root)
    return root, manifest, files


if __name__ == "__main__":
    raise SystemExit(gateway.main())

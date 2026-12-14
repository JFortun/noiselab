#!/usr/bin/env python3
"""Attach the built binaries to the draft release and publish it.

Run by the publish job of release.yml. The workflow passes the artifact
directory and the tag as arguments.

Usage:
    python3 publish.py <dist-dir> <tag>
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def fail(message: str) -> None:
    """Abort with a GitHub Actions error annotation."""
    print(f"::error::{message}")
    raise SystemExit(1)


def main() -> None:
    if len(sys.argv) != 3:
        fail("usage: publish.py <dist-dir> <tag>")

    tag = sys.argv[2]
    assets = sorted(p for p in Path(sys.argv[1]).rglob("*") if p.is_file())
    if not assets:
        fail("no assets found to upload")

    for asset in assets:
        print(f"{asset.name}\t{asset.stat().st_size} bytes")

    subprocess.run(
        ["gh", "release", "upload", tag, *map(str, assets), "--clobber"], check=True
    )
    subprocess.run(["gh", "release", "edit", tag, "--draft=false"], check=True)


if __name__ == "__main__":
    main()

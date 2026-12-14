#!/usr/bin/env python3
"""Package a freshly built release binary into a distributable archive.

Run by the build job of release.yml. The workflow passes the target triple,
binary name, and archive format as positional arguments and the version in the
VERSION environment variable.

Usage:
    VERSION=0.1.0 python3 package.py <target> <binary> <archive>
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

DIST = Path("dist")


def fail(message: str) -> None:
    """Abort with a GitHub Actions error annotation."""
    print(f"::error::{message}")
    raise SystemExit(1)


def main() -> None:
    if len(sys.argv) != 4:
        fail("usage: package.py <target> <binary> <archive>")
    target, binary, archive = sys.argv[1:4]

    name = f"noiselab-{os.environ['VERSION']}-{target}"
    source = Path("target", target, "release", binary)
    if not source.is_file():
        fail(f"built binary not found at {source}")

    DIST.mkdir(exist_ok=True)
    for item in DIST.iterdir():
        item.unlink() if item.is_file() else shutil.rmtree(item)
    shutil.copy2(source, DIST / binary)

    match archive:
        case "zip":
            subprocess.run(
                ["7z", "a", "-bd", "-y", str(DIST / f"{name}.zip"), str(DIST / binary)],
                check=True,
            )
        case "tar.gz":
            subprocess.run(
                ["tar", "-czf", str(DIST / f"{name}.tar.gz"), "-C", str(DIST), binary],
                check=True,
            )
        case _:
            fail(f"unknown archive format: {archive}")

    (DIST / binary).unlink()
    for item in sorted(DIST.iterdir()):
        print(f"{item.name}\t{item.stat().st_size} bytes")


if __name__ == "__main__":
    main()

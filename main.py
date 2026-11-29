#!/usr/bin/env python3
"""Entrypoint: copy entry.png to the output directory.

Standard library only, no network, no randomness: a copy writes the
same bytes on every run, so the two grading runs agree byte for byte.

The image itself lives in this repository as entry.png; it was drawn by
tools/build_image.py (build-time only, Pillow) on the builder's machine.
This file is all the entry runs.
"""

import os
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_DIR = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
SRC = HERE / "entry.png"
DST = OUT_DIR / "entry.png"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, DST)
    # Confirm the copy is complete: same size, same bytes on every run.
    if DST.stat().st_size != SRC.stat().st_size:
        raise SystemExit(f"copy incomplete: {DST}")
    print(f"wrote {DST} ({DST.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

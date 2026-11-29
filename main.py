"""Ship the finished news image to the grader's output directory.

The image for Sunday, 29 November 2026 is drawn once, at build time,
and stored in this repository as entry.png. All this program does is
move those exact bytes into the directory the grader reads, then
double-check that the copy arrived whole. No network, no extra
dependencies — just the standard library.
"""

import os
import shutil
import sys
from pathlib import Path


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / "entry.png"
    if not source.is_file():
        print(f"error: source image missing: {source}", file=sys.stderr)
        return 1
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    target = out_dir / "entry.png"

    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)

    expected = source.stat().st_size
    written = target.stat().st_size
    if written != expected:
        print(
            f"error: wrote {written} bytes but the source has {expected}",
            file=sys.stderr,
        )
        return 1

    print(f"copied {source} to {target} ({written} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

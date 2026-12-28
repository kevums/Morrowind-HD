#!/usr/bin/env python3
"""Verify that Cell archives keep per-object global TOC sections bounded."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path


SECTION = re.compile(r"^\s*\d+\s+(\.toc1?)\s+([0-9a-fA-F]+)\s+")


def section_sizes(objdump: Path, archive: Path) -> dict[str, list[int]]:
    result = subprocess.run(
        [str(objdump), "-h", str(archive)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    sizes: dict[str, list[int]] = {".toc": [], ".toc1": []}
    for line in result.stdout.splitlines():
        match = SECTION.match(line)
        if match:
            sizes[match.group(1)].append(int(match.group(2), 16))
    return sizes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--objdump", required=True, type=Path)
    parser.add_argument("--max-toc-bytes", type=int, default=8)
    parser.add_argument("--require-toc1", action="store_true")
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()

    if args.max_toc_bytes < 0:
        parser.error("--max-toc-bytes must not be negative")
    if not args.objdump.is_file():
        parser.error(f"objdump is missing: {args.objdump}")

    failed = False
    toc1_sections = 0
    for archive in args.archives:
        if not archive.is_file() or archive.stat().st_size == 0:
            print(f"PPU_TOC_AUDIT archive={archive} missing=1 passed=0")
            failed = True
            continue
        sizes = section_sizes(args.objdump, archive)
        toc = sizes[".toc"]
        toc1 = sizes[".toc1"]
        toc_max = max(toc, default=0)
        toc1_sections += len(toc1)
        passed = toc_max <= args.max_toc_bytes
        failed = failed or not passed
        print(
            "PPU_TOC_AUDIT"
            f" archive={archive}"
            f" toc_sections={len(toc)}"
            f" toc_total={sum(toc)}"
            f" toc_max={toc_max}"
            f" toc1_sections={len(toc1)}"
            f" toc1_total={sum(toc1)}"
            f" passed={int(passed)}"
        )

    if args.require_toc1 and toc1_sections == 0:
        print("PPU_TOC_AUDIT require_toc1=1 observed=0 passed=0")
        failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())

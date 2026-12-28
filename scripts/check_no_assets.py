#!/usr/bin/env python3
"""Fail when tracked files look like proprietary game/mod payloads."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path, PurePosixPath


BLOCKED_EXACT = {
    "morrowind.esm",
    "morrowind.bsa",
    "tribunal.esm",
    "tribunal.bsa",
    "bloodmoon.esm",
    "bloodmoon.bsa",
}
BLOCKED_SUFFIXES = {
    ".esm", ".esp", ".omwaddon", ".omwgame", ".bsa", ".ba2", ".pak",
    ".bik", ".avi", ".mp4", ".mpeg", ".mpg", ".webm", ".wmv",
    ".rar", ".7z", ".zip",
}
BLOCKED_PARTS = {"data files", "morrowind", "mods"}
BLOCKED_GENERATED_NAMES = {"generatednifscenefixture.hpp"}
MAX_TRACKED_BYTES = 16 * 1024 * 1024


def tracked_files(root: Path) -> list[Path]:
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        stdout=subprocess.PIPE,
    )
    return [root / item.decode("utf-8") for item in result.stdout.split(b"\0") if item]


def violations(root: Path) -> list[str]:
    problems: list[str] = []
    synthetic_root = PurePosixPath("tests/fixtures/synthetic")
    for path in tracked_files(root):
        relative = PurePosixPath(path.relative_to(root).as_posix())
        folded_parts = {part.casefold() for part in relative.parts}
        folded_name = relative.name.casefold()
        suffix = relative.suffix.casefold()

        if folded_name in BLOCKED_GENERATED_NAMES:
            problems.append(f"cache-only generated content fixture: {relative}")
        elif folded_name in BLOCKED_EXACT:
            problems.append(f"proprietary game file: {relative}")
        elif suffix in BLOCKED_SUFFIXES:
            problems.append(f"blocked payload/archive extension: {relative}")
        elif folded_parts.intersection(BLOCKED_PARTS):
            problems.append(f"blocked game/mod directory: {relative}")

        if path.is_file() and path.stat().st_size > MAX_TRACKED_BYTES:
            problems.append(f"oversized tracked file ({path.stat().st_size} bytes): {relative}")

        if suffix in {".nif", ".dds", ".tga"} and synthetic_root not in relative.parents:
            problems.append(f"binary asset outside synthetic fixtures: {relative}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    problems = violations(root)
    if problems:
        print("No-assets policy failed:", file=sys.stderr)
        for problem in problems:
            print(f"- {problem}", file=sys.stderr)
        return 1
    print("No-assets policy passed for all tracked files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

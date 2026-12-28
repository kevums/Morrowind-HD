#!/usr/bin/env python3
"""Reject PS3 executables that branch to incompatible savres helpers."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


SAVRES_BRANCH = re.compile(
    r"\b(?:b|ba|bl|bla)\s+[^<]*<[^>]*(?:_savef|_restf|_saveg|_restg)[^>]*>"
)


def find_savres_branches(objdump: Path, executable: Path) -> list[str]:
    command = [str(objdump), "-d", "-C", str(executable)]
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert process.stdout is not None
    matches = [line.rstrip() for line in process.stdout if SAVRES_BRANCH.search(line)]
    _, stderr = process.communicate()
    if process.returncode:
        raise RuntimeError(
            f"objdump failed with exit code {process.returncode}: {stderr.strip()}"
        )
    return matches


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("--objdump", required=True, type=Path)
    args = parser.parse_args()
    executable = args.executable.resolve(strict=True)
    objdump = args.objdump.resolve(strict=True)
    matches = find_savres_branches(objdump, executable)
    if matches:
        print(
            "PS3_INLINE_SAVRES_FAIL "
            f"executable={executable} branches={len(matches)}"
        )
        for line in matches[:40]:
            print(line)
        if len(matches) > 40:
            print(f"... {len(matches) - 40} more")
        return 1
    print(f"PS3_INLINE_SAVRES_PASS executable={executable} branches=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create a semantics-preserving bytearray variant of the pinned PS3 PKG tool."""

from __future__ import annotations

import argparse
from pathlib import Path


INITIAL_ASSEMBLY = 'dataToEncrypt = b""'
PUBLISH_SIZE = "\theader.dataSize = len(dataToEncrypt)"


def optimize_source(source: str) -> str:
    if source.count(INITIAL_ASSEMBLY) != 1 or source.count(PUBLISH_SIZE) != 1:
        raise ValueError("pinned pkg.py assembly contract changed")
    result = source.replace(INITIAL_ASSEMBLY, "dataToEncrypt = bytearray()", 1)
    return result.replace(
        PUBLISH_SIZE,
        "\tdataToEncrypt = bytes(dataToEncrypt)\n" + PUBLISH_SIZE,
        1,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.read_text(encoding="utf-8")
    optimized = optimize_source(source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(optimized, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

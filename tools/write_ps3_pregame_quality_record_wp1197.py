#!/usr/bin/env python3
"""Rewrite only the graphics-quality bits in a PS3 pre-game record."""

from __future__ import annotations

import argparse
import hashlib
import json
import zlib
from pathlib import Path


RECORD_SIZE = 16
MAGIC = b"OMPI"
VERSION = 5
QUALITY_MASK = 0xC0
QUALITY_SHIFT = 6
QUALITY_CODES = {"performance": 0, "balanced": 1, "quality": 2}


def crc32(record: bytes | bytearray) -> int:
    return zlib.crc32(record[:12]) & 0xFFFFFFFF


def validate_record(record: bytes | bytearray) -> None:
    if len(record) != RECORD_SIZE:
        raise ValueError(f"expected {RECORD_SIZE} bytes, found {len(record)}")
    if record[:4] != MAGIC:
        raise ValueError("pre-game record magic is not OMPI")
    if int.from_bytes(record[4:6], "little") != VERSION:
        raise ValueError("pre-game record is not version 5")
    if int.from_bytes(record[6:8], "little") != RECORD_SIZE:
        raise ValueError("pre-game record size field is not 16")
    stored_crc = int.from_bytes(record[12:16], "little")
    if stored_crc != crc32(record):
        raise ValueError("pre-game record CRC is invalid")
    quality = (record[11] & QUALITY_MASK) >> QUALITY_SHIFT
    if quality not in QUALITY_CODES.values():
        raise ValueError("pre-game record graphics-quality field is invalid")


def rewrite_quality(record: bytes, preset: str) -> bytes:
    validate_record(record)
    code = QUALITY_CODES[preset.casefold()]
    rewritten = bytearray(record)
    rewritten[11] = (rewritten[11] & ~QUALITY_MASK) | (code << QUALITY_SHIFT)
    rewritten[12:16] = crc32(rewritten).to_bytes(4, "little")
    validate_record(rewritten)
    return bytes(rewritten)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--preset", choices=tuple(QUALITY_CODES), required=True
    )
    args = parser.parse_args()

    source = args.input.read_bytes()
    rewritten = rewrite_quality(source, args.preset)
    args.output.write_bytes(rewritten)
    print(
        json.dumps(
            {
                "schema_version": 1,
                "preset": args.preset,
                "quality_code": QUALITY_CODES[args.preset],
                "input_sha256": hashlib.sha256(source).hexdigest(),
                "output_sha256": hashlib.sha256(rewritten).hexdigest(),
                "record_hex": rewritten.hex(),
                "crc32": f"{crc32(rewritten):08x}",
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

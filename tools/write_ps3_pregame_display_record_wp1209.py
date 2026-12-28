#!/usr/bin/env python3
"""Rewrite only display-profile and stereo-depth bits in a PS3 pre-game record."""

from __future__ import annotations

import argparse
import hashlib
import json
import zlib
from pathlib import Path


RECORD_SIZE = 16
MAGIC = b"OMPI"
VERSION = 5
DISPLAY_PROFILE_MASK = 0x1C
DISPLAY_PROFILE_SHIFT = 2
STEREO_DEPTH_MASK = 0x3E
STEREO_DEPTH_SHIFT = 1
DISPLAY_PROFILES = {
    "720p60": 0,
    "1080p30": 1,
    "frame-packed-720p30": 2,
    "frame-sequential-720p30": 3,
    "side-by-side-1080p30": 4,
}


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
    if int.from_bytes(record[12:16], "little") != crc32(record):
        raise ValueError("pre-game record CRC is invalid")
    profile = (record[8] & DISPLAY_PROFILE_MASK) >> DISPLAY_PROFILE_SHIFT
    depth = (record[9] & STEREO_DEPTH_MASK) >> STEREO_DEPTH_SHIFT
    if profile not in DISPLAY_PROFILES.values():
        raise ValueError("pre-game display profile is invalid")
    if not 0 <= depth <= 20:
        raise ValueError("pre-game stereo depth is invalid")


def rewrite_display(record: bytes, profile: str, depth: int) -> bytes:
    validate_record(record)
    code = DISPLAY_PROFILES[profile.casefold()]
    if not 0 <= depth <= 20:
        raise ValueError("stereo depth must be between 0 and 20")
    rewritten = bytearray(record)
    rewritten[8] = (
        (rewritten[8] & ~DISPLAY_PROFILE_MASK)
        | (code << DISPLAY_PROFILE_SHIFT)
    )
    rewritten[9] = (
        (rewritten[9] & ~STEREO_DEPTH_MASK)
        | (depth << STEREO_DEPTH_SHIFT)
    )
    rewritten[12:16] = crc32(rewritten).to_bytes(4, "little")
    validate_record(rewritten)
    return bytes(rewritten)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=tuple(DISPLAY_PROFILES), required=True)
    parser.add_argument("--depth-step", type=int, choices=range(21), required=True)
    args = parser.parse_args()

    source = args.input.read_bytes()
    rewritten = rewrite_display(source, args.profile, args.depth_step)
    args.output.write_bytes(rewritten)
    print(
        json.dumps(
            {
                "schema_version": 1,
                "profile": args.profile,
                "profile_code": DISPLAY_PROFILES[args.profile],
                "depth_step": args.depth_step,
                "depth_scale": args.depth_step / 10,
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

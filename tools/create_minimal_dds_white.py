#!/usr/bin/env python3
"""Create a deterministic, license-clean 2x2 opaque-white DDS texture."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from dataclasses import dataclass
from pathlib import Path


WIDTH = 2
HEIGHT = 2
PIXEL = b"\xff\xff\xff\xff"
DDS_MAGIC = b"DDS "


@dataclass(frozen=True)
class MinimalDds:
    width: int
    height: int
    bits_per_pixel: int
    pixels: bytes


def build_minimal_dds_white() -> bytes:
    header = struct.pack(
        "<31I",
        124,  # DDS_HEADER size
        0x100F,  # caps, height, width, pitch, pixel format
        HEIGHT,
        WIDTH,
        WIDTH * 4,
        0,  # depth
        0,  # mipmap count
        *([0] * 11),
        32,  # DDS_PIXELFORMAT size
        0x41,  # RGB and alpha pixels
        0,  # no FourCC
        32,
        0x00FF0000,
        0x0000FF00,
        0x000000FF,
        0xFF000000,
        0x1000,  # DDSCAPS_TEXTURE
        0,
        0,
        0,
        0,
    )
    return DDS_MAGIC + header + PIXEL * (WIDTH * HEIGHT)


def parse_minimal_dds_white(data: bytes) -> MinimalDds:
    expected = build_minimal_dds_white()
    if data != expected:
        raise ValueError("diagnostic white DDS layout drifted")
    if len(data) != 144:
        raise AssertionError("diagnostic white DDS size drifted")
    return MinimalDds(WIDTH, HEIGHT, 32, data[128:])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"output already exists (use --force): {args.output}")
    data = build_minimal_dds_white()
    parsed = parse_minimal_dds_white(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(
        json.dumps(
            {
                "schema_version": 1,
                "path": str(args.output.resolve()),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "width": parsed.width,
                "height": parsed.height,
                "bits_per_pixel": parsed.bits_per_pixel,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

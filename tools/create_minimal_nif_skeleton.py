#!/usr/bin/env python3
"""Create a deterministic, geometry-free NetImmerse 4.0.0.2 skeleton root."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from dataclasses import dataclass
from pathlib import Path


HEADER = b"NetImmerse File Format, Version 4.0.0.2\n"
VERSION = 0x04000002
ROOT_NAME = "Bip01"
U32 = struct.Struct("<I")
I32 = struct.Struct("<i")
U16 = struct.Struct("<H")
TRANSFORM = struct.Struct("<13f")


@dataclass(frozen=True)
class MinimalNifSkeleton:
    version: int
    records: int
    record_type: str
    root_name: str
    roots: tuple[int, ...]


def sized_string(value: str) -> bytes:
    encoded = value.encode("ascii")
    if not encoded or b"\0" in encoded:
        raise ValueError("NIF strings must be non-empty ASCII without NUL")
    return U32.pack(len(encoded)) + encoded


def build_minimal_nif_skeleton() -> bytes:
    identity_transform_and_velocity = TRANSFORM.pack(
        0.0,
        0.0,
        0.0,
        1.0,
        0.0,
        0.0,
        0.0,
        1.0,
        0.0,
        0.0,
        0.0,
        1.0,
        1.0,
    ) + struct.pack("<3f", 0.0, 0.0, 0.0)
    node = b"".join(
        (
            sized_string("NiNode"),
            sized_string(ROOT_NAME),
            I32.pack(-1),  # no extra-data chain
            I32.pack(-1),  # no controller
            U16.pack(0),  # node flags
            identity_transform_and_velocity,
            U32.pack(0),  # no properties
            I32.pack(0),  # no bounds (4.0 bool is a 32-bit value)
            U32.pack(0),  # no children
            U32.pack(0),  # no effects
        )
    )
    return b"".join(
        (
            HEADER,
            U32.pack(VERSION),
            U32.pack(1),
            node,
            U32.pack(1),
            I32.pack(0),
        )
    )


def take_sized_string(data: bytes, offset: int) -> tuple[str, int]:
    if offset + U32.size > len(data):
        raise ValueError("truncated NIF string length")
    (size,) = U32.unpack_from(data, offset)
    offset += U32.size
    end = offset + size
    if not size or end > len(data):
        raise ValueError("invalid NIF string length")
    try:
        value = data[offset:end].decode("ascii", "strict")
    except UnicodeDecodeError as error:
        raise ValueError("NIF string is not ASCII") from error
    if "\0" in value:
        raise ValueError("NIF string contains NUL")
    return value, end


def parse_minimal_nif_skeleton(data: bytes) -> MinimalNifSkeleton:
    if not data.startswith(HEADER):
        raise ValueError("invalid diagnostic NIF header")
    offset = len(HEADER)
    if offset + 8 > len(data):
        raise ValueError("truncated diagnostic NIF header")
    version, records = struct.unpack_from("<II", data, offset)
    offset += 8
    record_type, offset = take_sized_string(data, offset)
    root_name, offset = take_sized_string(data, offset)
    expected_body = b"".join(
        (
            I32.pack(-1),
            I32.pack(-1),
            U16.pack(0),
            TRANSFORM.pack(
                0.0,
                0.0,
                0.0,
                1.0,
                0.0,
                0.0,
                0.0,
                1.0,
                0.0,
                0.0,
                0.0,
                1.0,
                1.0,
            ),
            struct.pack("<3f", 0.0, 0.0, 0.0),
            U32.pack(0),
            I32.pack(0),
            U32.pack(0),
            U32.pack(0),
        )
    )
    end = offset + len(expected_body)
    if data[offset:end] != expected_body:
        raise ValueError("diagnostic NiNode body drifted")
    offset = end
    if offset + 8 != len(data):
        raise ValueError("invalid diagnostic NIF root table")
    root_count, root_index = struct.unpack_from("<Ii", data, offset)
    result = MinimalNifSkeleton(
        version=version,
        records=records,
        record_type=record_type,
        root_name=root_name,
        roots=(root_index,) if root_count == 1 else (),
    )
    if result != MinimalNifSkeleton(VERSION, 1, "NiNode", ROOT_NAME, (0,)):
        raise ValueError("diagnostic NIF skeleton does not match")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"output already exists (use --force): {args.output}")
    data = build_minimal_nif_skeleton()
    parsed = parse_minimal_nif_skeleton(data)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    print(
        json.dumps(
            {
                "schema_version": 1,
                "path": str(args.output.resolve()),
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
                "version": f"0x{parsed.version:08x}",
                "records": parsed.records,
                "root": parsed.root_name,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

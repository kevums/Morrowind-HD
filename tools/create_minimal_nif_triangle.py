#!/usr/bin/env python3
"""Create a deterministic, license-clean NetImmerse 4.0.0.2 triangle."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from dataclasses import dataclass
from pathlib import Path

import create_minimal_nif_skeleton as skeleton


HEADER = skeleton.HEADER
VERSION = skeleton.VERSION
SHAPE_NAME = "OpenMW PS3 Diagnostic Triangle"
TEXTURE_NAME = "OpenMW PS3 Diagnostic Texture"
TEXTURE_FILE = "openmw_ps3_triangle.dds"
VERTICES = (
    (-128.0, 0.0, -64.0),
    (128.0, 0.0, -64.0),
    (0.0, 0.0, 192.0),
)
NORMALS = ((0.0, -1.0, 0.0),) * 3
COLORS = (
    (1.0, 0.0, 0.0, 1.0),
    (0.0, 1.0, 0.0, 1.0),
    (0.0, 0.0, 1.0, 1.0),
)
UVS = ((0.0, 1.0), (1.0, 1.0), (0.5, 0.0))
INDICES = (0, 1, 2)
U32 = struct.Struct("<I")
I32 = struct.Struct("<i")
U16 = struct.Struct("<H")
VEC3 = struct.Struct("<3f")
VEC4 = struct.Struct("<4f")
VEC2 = struct.Struct("<2f")


@dataclass(frozen=True)
class MinimalNifTriangle:
    version: int
    records: int
    shape_name: str
    vertices: tuple[tuple[float, float, float], ...]
    normals: tuple[tuple[float, float, float], ...]
    colors: tuple[tuple[float, float, float, float], ...]
    uvs: tuple[tuple[float, float], ...]
    indices: tuple[int, ...]
    texture_file: str
    roots: tuple[int, ...]


def object_net_body(name: str) -> bytes:
    encoded_name = skeleton.sized_string(name) if name else U32.pack(0)
    return b"".join(
        (
            encoded_name,
            I32.pack(-1),  # no extra-data chain
            I32.pack(-1),  # no controller
        )
    )


def av_object_body() -> bytes:
    transform = struct.pack(
        "<13f",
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
    )
    return b"".join(
        (
            object_net_body(SHAPE_NAME),
            U16.pack(0),
            transform,
            VEC3.pack(0.0, 0.0, 0.0),  # velocity
            U32.pack(1),  # one NiTexturingProperty
            I32.pack(2),
            I32.pack(0),  # no bounds (4.0 bool is a 32-bit value)
        )
    )


def texturing_property_body() -> bytes:
    return b"".join(
        (
            object_net_body(""),
            U16.pack(0),  # property flags
            U32.pack(2),  # modulate
            U32.pack(1),  # one texture slot: base texture
            I32.pack(1),  # base texture enabled (4.0 bool)
            I32.pack(3),  # NiSourceTexture
            U32.pack(3),  # wrap S and T
            U32.pack(2),  # trilinear filtering
            U32.pack(0),  # UV set zero
            U32.pack(0),  # PS2 filtering settings
            U16.pack(0),  # 4.0 unknown field
        )
    )


def source_texture_body() -> bytes:
    return b"".join(
        (
            object_net_body(TEXTURE_NAME),
            struct.pack("<B", 1),  # external texture
            skeleton.sized_string(TEXTURE_FILE),
            U32.pack(5),  # default pixel layout
            U32.pack(0),  # no mipmaps
            U32.pack(0),  # no texture alpha
            struct.pack("<B", 1),  # static texture
        )
    )


def build_minimal_nif_triangle() -> bytes:
    shape = b"".join(
        (
            skeleton.sized_string("NiTriShape"),
            av_object_body(),
            I32.pack(1),  # NiTriShapeData
            I32.pack(-1),  # no skin instance
        )
    )
    data = b"".join(
        (
            skeleton.sized_string("NiTriShapeData"),
            U16.pack(len(VERTICES)),
            I32.pack(1),  # vertices present
            b"".join(VEC3.pack(*value) for value in VERTICES),
            I32.pack(1),  # normals present
            b"".join(VEC3.pack(*value) for value in NORMALS),
            VEC3.pack(0.0, 0.0, 64.0),
            struct.pack("<f", 256.0),
            I32.pack(1),  # vertex colors present
            b"".join(VEC4.pack(*value) for value in COLORS),
            U16.pack(1),  # one UV set in NetImmerse 4.0
            I32.pack(1),  # UV data present
            b"".join(VEC2.pack(*value) for value in UVS),
            U16.pack(1),  # triangle count
            U32.pack(len(INDICES)),
            struct.pack("<3H", *INDICES),
            U16.pack(0),  # match-group count
        )
    )
    return b"".join(
        (
            HEADER,
            U32.pack(VERSION),
            U32.pack(4),
            shape,
            data,
            skeleton.sized_string("NiTexturingProperty"),
            texturing_property_body(),
            skeleton.sized_string("NiSourceTexture"),
            source_texture_body(),
            U32.pack(1),
            I32.pack(0),
        )
    )


def take(data: bytes, offset: int, value: bytes, field: str) -> int:
    end = offset + len(value)
    if data[offset:end] != value:
        raise ValueError(f"diagnostic NIF {field} drifted")
    return end


def parse_minimal_nif_triangle(data: bytes) -> MinimalNifTriangle:
    if not data.startswith(HEADER):
        raise ValueError("invalid diagnostic triangle NIF header")
    offset = len(HEADER)
    if offset + 8 > len(data):
        raise ValueError("truncated diagnostic triangle NIF header")
    version, records = struct.unpack_from("<II", data, offset)
    offset += 8
    record_type, offset = skeleton.take_sized_string(data, offset)
    if record_type != "NiTriShape":
        raise ValueError("diagnostic NIF root is not NiTriShape")
    shape_name, shape_name_end = skeleton.take_sized_string(av_object_body(), 0)
    if shape_name != SHAPE_NAME:
        raise AssertionError("diagnostic shape name drifted internally")
    offset = take(data, offset, av_object_body()[:shape_name_end], "shape name")
    offset = take(
        data,
        offset,
        av_object_body()[shape_name_end:] + I32.pack(1) + I32.pack(-1),
        "shape body",
    )
    record_type, offset = skeleton.take_sized_string(data, offset)
    if record_type != "NiTriShapeData":
        raise ValueError("diagnostic NIF data record is not NiTriShapeData")
    expected_data = b"".join(
        (
            U16.pack(len(VERTICES)),
            I32.pack(1),
            b"".join(VEC3.pack(*value) for value in VERTICES),
            I32.pack(1),
            b"".join(VEC3.pack(*value) for value in NORMALS),
            VEC3.pack(0.0, 0.0, 64.0),
            struct.pack("<f", 256.0),
            I32.pack(1),
            b"".join(VEC4.pack(*value) for value in COLORS),
            U16.pack(1),
            I32.pack(1),
            b"".join(VEC2.pack(*value) for value in UVS),
            U16.pack(1),
            U32.pack(len(INDICES)),
            struct.pack("<3H", *INDICES),
            U16.pack(0),
        )
    )
    offset = take(data, offset, expected_data, "triangle data")
    record_type, offset = skeleton.take_sized_string(data, offset)
    if record_type != "NiTexturingProperty":
        raise ValueError("diagnostic NIF has no texturing property")
    offset = take(data, offset, texturing_property_body(), "texturing property")
    record_type, offset = skeleton.take_sized_string(data, offset)
    if record_type != "NiSourceTexture":
        raise ValueError("diagnostic NIF has no source texture")
    offset = take(data, offset, source_texture_body(), "source texture")
    if offset + 8 != len(data):
        raise ValueError("invalid diagnostic triangle NIF root table")
    root_count, root_index = struct.unpack_from("<Ii", data, offset)
    result = MinimalNifTriangle(
        version=version,
        records=records,
        shape_name=shape_name,
        vertices=VERTICES,
        normals=NORMALS,
        colors=COLORS,
        uvs=UVS,
        indices=INDICES,
        texture_file=TEXTURE_FILE,
        roots=(root_index,) if root_count == 1 else (),
    )
    expected = MinimalNifTriangle(
        VERSION,
        4,
        SHAPE_NAME,
        VERTICES,
        NORMALS,
        COLORS,
        UVS,
        INDICES,
        TEXTURE_FILE,
        (0,),
    )
    if result != expected:
        raise ValueError("diagnostic NIF triangle does not match")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"output already exists (use --force): {args.output}")
    data = build_minimal_nif_triangle()
    parsed = parse_minimal_nif_triangle(data)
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
                "shape": parsed.shape_name,
                "vertices": len(parsed.vertices),
                "uv_sets": 1,
                "triangles": len(parsed.indices) // 3,
                "texture": parsed.texture_file,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

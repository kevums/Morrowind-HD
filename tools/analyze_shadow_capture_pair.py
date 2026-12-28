#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
from pathlib import Path


MAGIC = b"OMWPS3LW"
SCHEMA_VERSION = 1
SUPPORTED_SCHEMA_VERSIONS = (1, 2)
HEADER_BYTES = 64
FRAME_STATE_BYTES = 56
GEOMETRY_RECORD_BYTES = 24
TEXTURE_RECORD_BYTES = 40
PACKET_RECORD_BYTES = 1156
PROGRAM_OFFSET = 4
SHADOW_ALPHA_PROGRAM = 2
PROJECTION_10_OFFSET = 812
MODEL_VIEW_11_OFFSET = 880


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def f32(data: bytes, offset: int) -> float:
    return struct.unpack_from("<f", data, offset)[0]


def to_f32(value: float) -> float:
    return struct.unpack("<f", struct.pack("<f", value))[0]


def f32_bits(value: float) -> str:
    return f"0x{struct.unpack('<I', struct.pack('<f', value))[0]:08x}"


def packet_start(data: bytes) -> tuple[int, int, int, int, int]:
    if len(data) < HEADER_BYTES or data[:8] != MAGIC:
        raise ValueError("invalid native-world capture magic")
    schema, header, geometry, textures, packets, triangles = struct.unpack_from(
        "<IIIIII", data, 8
    )
    if schema not in SUPPORTED_SCHEMA_VERSIONS or header != HEADER_BYTES:
        raise ValueError("unsupported native-world capture schema")
    if struct.unpack_from("<Q", data, 56)[0] != len(data):
        raise ValueError("native-world capture byte count does not match the file")

    offset = HEADER_BYTES + FRAME_STATE_BYTES
    for _ in range(geometry):
        if offset + GEOMETRY_RECORD_BYTES > len(data):
            raise ValueError("truncated geometry record")
        vertex_bytes, index_bytes = struct.unpack_from("<II", data, offset + 12)
        offset += GEOMETRY_RECORD_BYTES + vertex_bytes + index_bytes
        offset = (offset + 3) & ~3
    for _ in range(textures):
        if offset + TEXTURE_RECORD_BYTES > len(data):
            raise ValueError("truncated texture record")
        native_bytes = u32(data, offset + 36)
        offset += TEXTURE_RECORD_BYTES + native_bytes
    if offset + packets * PACKET_RECORD_BYTES != len(data):
        raise ValueError("packet section does not consume the exact capture")
    for packet in range(packets):
        mask, reserved = data[offset + packet * PACKET_RECORD_BYTES + 18:offset + packet * PACKET_RECORD_BYTES + 20]
        if reserved != 0 or (mask != 0 if schema == 1 else mask > 15):
            raise ValueError("invalid capture color mask or reserved byte")
    return offset, geometry, textures, packets, triangles


def analyze(base_path: Path, second_path: Path) -> dict[str, object]:
    base = base_path.read_bytes()
    second = second_path.read_bytes()
    if len(base) != len(second):
        raise ValueError("shadow captures have different lengths")
    base_info = packet_start(base)
    second_info = packet_start(second)
    if base_info != second_info:
        raise ValueError("shadow capture headers disagree")
    start, geometry, textures, packets, triangles = base_info
    if base[:start] != second[:start]:
        raise ValueError("shadow resources are not byte-identical")
    if packets == 0:
        raise ValueError("shadow capture has no packets")

    projection_target: float | None = None
    model_view_delta: float | None = None
    differing_bytes = 0
    for packet in range(packets):
        begin = start + packet * PACKET_RECORD_BYTES
        end = begin + PACKET_RECORD_BYTES
        if base[begin + PROGRAM_OFFSET] != SHADOW_ALPHA_PROGRAM \
                or second[begin + PROGRAM_OFFSET] != SHADOW_ALPHA_PROGRAM:
            raise ValueError("shadow capture contains a non-ShadowAlpha packet")
        allowed = (
            (PROJECTION_10_OFFSET, PROJECTION_10_OFFSET + 4),
            (MODEL_VIEW_11_OFFSET, MODEL_VIEW_11_OFFSET + 4),
        )
        cursor = begin
        for relative_start, relative_end in allowed:
            absolute_start = begin + relative_start
            absolute_end = begin + relative_end
            if base[cursor:absolute_start] != second[cursor:absolute_start]:
                raise ValueError("shadow packets differ outside the finite matrix delta")
            differing_bytes += sum(
                left != right
                for left, right in zip(
                    base[absolute_start:absolute_end], second[absolute_start:absolute_end]
                )
            )
            cursor = absolute_end
        if base[cursor:end] != second[cursor:end]:
            raise ValueError("shadow packets differ outside the finite matrix delta")

        projection = f32(second, begin + PROJECTION_10_OFFSET)
        if not math.isfinite(projection):
            raise ValueError("second shadow projection override is not finite")
        if projection_target is None:
            projection_target = projection
        elif f32_bits(projection) != f32_bits(projection_target):
            raise ValueError("second shadow projection override is not constant")

        base_model_view = f32(base, begin + MODEL_VIEW_11_OFFSET)
        second_model_view = f32(second, begin + MODEL_VIEW_11_OFFSET)
        delta = to_f32(second_model_view - base_model_view)
        if not math.isfinite(delta) or to_f32(base_model_view + delta) != second_model_view:
            raise ValueError("model-view delta does not reconstruct the second shadow pass")
        if model_view_delta is None:
            model_view_delta = delta
        elif f32_bits(delta) != f32_bits(model_view_delta):
            raise ValueError("model-view delta is not constant across shadow packets")

    assert projection_target is not None
    assert model_view_delta is not None
    return {
        "schema_version": 1,
        "work_package": "WP-130M",
        "capture_kind": "native_shadow_pair_finite_delta",
        "base_fixture": {
            "path": str(base_path),
            "bytes": len(base),
            "sha256": hashlib.sha256(base).hexdigest(),
        },
        "second_fixture": {
            "path": str(second_path),
            "bytes": len(second),
            "sha256": hashlib.sha256(second).hexdigest(),
        },
        "geometry": geometry,
        "textures": textures,
        "packets": packets,
        "triangles": triangles,
        "packet_record_bytes": PACKET_RECORD_BYTES,
        "packet_section_offset": start,
        "differing_bytes": differing_bytes,
        "projection_override": {
            "index": 10,
            "value": projection_target,
            "bits": f32_bits(projection_target),
        },
        "model_view_add": {
            "index": 11,
            "value": model_view_delta,
            "bits": f32_bits(model_view_delta),
        },
        "resources_byte_identical": True,
        "packet_delta_finite": True,
        "reconstruction_exact": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate and reduce two schema-1 or schema-2 native shadow captures."
    )
    parser.add_argument("base", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"refusing to overwrite {args.output}")
    result = analyze(args.base.resolve(), args.second.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

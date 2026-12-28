#!/usr/bin/env python3
"""Inspect reference IDs and placements in one named ESM3 interior cell."""

from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import struct
from pathlib import Path


RECORD_HEADER = struct.Struct("<4sIII")
SUBRECORD_HEADER = struct.Struct("<4sI")
PLACEMENT = struct.Struct("<6f")


def text(value: bytes) -> str:
    return value.split(b"\0", 1)[0].decode("windows-1252")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_cell(path: Path, requested_cell: str) -> dict[str, object]:
    references: list[dict[str, object]] = []
    matching_cell_records = 0
    with path.open("rb") as stream, mmap.mmap(
        stream.fileno(), 0, access=mmap.ACCESS_READ
    ) as data:
        offset = 0
        while offset < len(data):
            if offset + RECORD_HEADER.size > len(data):
                raise ValueError(f"truncated record header at 0x{offset:x}")
            record_type, record_size, _unknown, _flags = RECORD_HEADER.unpack_from(data, offset)
            record_start = offset + RECORD_HEADER.size
            record_end = record_start + record_size
            if record_end > len(data):
                raise ValueError(f"truncated {record_type!r} record at 0x{offset:x}")
            offset = record_end
            if record_type != b"CELL":
                continue

            cell_name: str | None = None
            current: dict[str, object] | None = None
            record_references: list[dict[str, object]] = []
            sub_offset = record_start
            while sub_offset < record_end:
                if sub_offset + SUBRECORD_HEADER.size > record_end:
                    raise ValueError(f"truncated CELL subrecord at 0x{sub_offset:x}")
                sub_type, sub_size = SUBRECORD_HEADER.unpack_from(data, sub_offset)
                value_start = sub_offset + SUBRECORD_HEADER.size
                value_end = value_start + sub_size
                if value_end > record_end:
                    raise ValueError(f"truncated {sub_type!r} subrecord at 0x{sub_offset:x}")
                value = data[value_start:value_end]

                if sub_type == b"FRMR":
                    if current is not None:
                        record_references.append(current)
                    current = {"refnum": struct.unpack_from("<I", value)[0]}
                elif sub_type == b"NAME":
                    if current is None and cell_name is None:
                        cell_name = text(value)
                    elif current is not None and "id" not in current:
                        current["id"] = text(value)
                elif current is not None and sub_type == b"DATA" and sub_size == PLACEMENT.size:
                    px, py, pz, rx, ry, rz = PLACEMENT.unpack(value)
                    current["position"] = [px, py, pz]
                    current["rotation"] = [rx, ry, rz]
                elif current is not None and sub_type == b"XSCL" and sub_size == 4:
                    current["scale"] = struct.unpack("<f", value)[0]
                elif current is not None and sub_type == b"DELE":
                    current["deleted"] = True
                sub_offset = value_end

            if current is not None:
                record_references.append(current)
            if cell_name != requested_cell:
                continue
            matching_cell_records += 1
            references.extend(
                reference
                for reference in record_references
                if "id" in reference and "position" in reference
            )

    references.sort(key=lambda value: (str(value["id"]).casefold(), int(value["refnum"])))
    return {
        "schema_version": 1,
        "source_name": path.name,
        "source_bytes": path.stat().st_size,
        "source_sha256": sha256_file(path),
        "cell": requested_cell,
        "matching_cell_records": matching_cell_records,
        "references": references,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("cell")
    args = parser.parse_args()
    result = inspect_cell(args.master.resolve(strict=True), args.cell)
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
    return 0 if result["matching_cell_records"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

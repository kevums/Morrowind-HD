#!/usr/bin/env python3
"""Measure ESM3 cell-reference IDs without retaining any proprietary payload."""

from __future__ import annotations

import argparse
import json
import mmap
import struct
from pathlib import Path


RECORD_HEADER = struct.Struct("<4sIII")
SUBRECORD_HEADER = struct.Struct("<4sI")


def _normalized_id(value: bytes) -> bytes:
    return value.split(b"\0", 1)[0].lower()


def scan_master(path: Path) -> dict[str, object]:
    record_ids: set[bytes] = set()
    reference_ids: set[bytes] = set()
    reference_occurrences = 0
    cell_records = 0

    with path.open("rb") as stream, mmap.mmap(
        stream.fileno(), 0, access=mmap.ACCESS_READ
    ) as data:
        offset = 0
        while offset < len(data):
            if offset + RECORD_HEADER.size > len(data):
                raise ValueError(f"truncated record header in {path}: 0x{offset:x}")
            record_type, record_size, _unknown, _flags = RECORD_HEADER.unpack_from(
                data, offset
            )
            record_start = offset + RECORD_HEADER.size
            record_end = record_start + record_size
            if record_end > len(data):
                raise ValueError(f"truncated {record_type!r} record in {path}")

            is_cell = record_type == b"CELL"
            if is_cell:
                cell_records += 1
            inside_cell_ref = False
            sub_offset = record_start
            while sub_offset < record_end:
                if sub_offset + SUBRECORD_HEADER.size > record_end:
                    raise ValueError(
                        f"truncated subrecord header in {path}: 0x{sub_offset:x}"
                    )
                sub_type, sub_size = SUBRECORD_HEADER.unpack_from(data, sub_offset)
                value_start = sub_offset + SUBRECORD_HEADER.size
                value_end = value_start + sub_size
                if value_end > record_end:
                    raise ValueError(f"truncated {sub_type!r} subrecord in {path}")

                if is_cell and sub_type == b"FRMR":
                    inside_cell_ref = True
                elif sub_type == b"NAME":
                    value = _normalized_id(data[value_start:value_end])
                    if value:
                        if is_cell and inside_cell_ref:
                            reference_occurrences += 1
                            reference_ids.add(value)
                        else:
                            record_ids.add(value)
                sub_offset = value_end

            offset = record_end

    return {
        "path": str(path.resolve()),
        "bytes": path.stat().st_size,
        "cell_records": cell_records,
        "record_ids": record_ids,
        "reference_ids": reference_ids,
        "reference_occurrences": reference_occurrences,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("masters", nargs="+", type=Path)
    args = parser.parse_args()

    scans = [scan_master(path.resolve(strict=True)) for path in args.masters]
    record_ids = set().union(*(scan["record_ids"] for scan in scans))
    reference_ids = set().union(*(scan["reference_ids"] for scan in scans))
    new_reference_ids = reference_ids - record_ids

    result = {
        "schema": 1,
        "masters": [
            {
                key: value
                for key, value in scan.items()
                if key not in {"record_ids", "reference_ids"}
            }
            | {
                "unique_record_ids": len(scan["record_ids"]),
                "unique_reference_ids": len(scan["reference_ids"]),
            }
            for scan in scans
        ],
        "combined": {
            "unique_record_ids": len(record_ids),
            "unique_reference_ids": len(reference_ids),
            "reference_occurrences": sum(
                int(scan["reference_occurrences"]) for scan in scans
            ),
            "reference_ids_absent_from_record_ids": len(new_reference_ids),
            "reference_id_bytes_absent_from_record_ids": sum(
                len(value) for value in new_reference_ids
            ),
        },
    }
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

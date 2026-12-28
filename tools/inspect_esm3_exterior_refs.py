#!/usr/bin/env python3
"""Inspect owned ESM3 exterior references, definitions, and LAND by grid."""

from __future__ import annotations

import argparse
import hashlib
import json
import mmap
import struct
from collections import Counter
from pathlib import Path


RECORD_HEADER = struct.Struct("<4sIII")
SUBRECORD_HEADER = struct.Struct("<4sI")
PLACEMENT = struct.Struct("<6f")
CELL_DATA = struct.Struct("<Iii")
LAND_GRID = struct.Struct("<ii")


def text(value: bytes) -> str:
    return value.split(b"\0", 1)[0].decode("windows-1252")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def subrecords(data: mmap.mmap, start: int, end: int):
    offset = start
    while offset < end:
        if offset + SUBRECORD_HEADER.size > end:
            raise ValueError(f"truncated subrecord header at 0x{offset:x}")
        kind, size = SUBRECORD_HEADER.unpack_from(data, offset)
        value_start = offset + SUBRECORD_HEADER.size
        value_end = value_start + size
        if value_end > end:
            raise ValueError(f"truncated {kind!r} subrecord at 0x{offset:x}")
        yield kind, data[value_start:value_end]
        offset = value_end


def inspect_exterior(path: Path, center: tuple[int, int], radius: int) -> dict[str, object]:
    targets = {
        (center[0] + dx, center[1] + dy)
        for dx in range(-radius, radius + 1)
        for dy in range(-radius, radius + 1)
    }
    definitions: dict[str, dict[str, str]] = {}
    cells: dict[tuple[int, int], dict[str, object]] = {}
    lands: set[tuple[int, int]] = set()

    with path.open("rb") as stream, mmap.mmap(
        stream.fileno(), 0, access=mmap.ACCESS_READ
    ) as data:
        offset = 0
        while offset < len(data):
            if offset + RECORD_HEADER.size > len(data):
                raise ValueError(f"truncated record header at 0x{offset:x}")
            record_type, record_size, _unknown, record_flags = RECORD_HEADER.unpack_from(
                data, offset
            )
            record_start = offset + RECORD_HEADER.size
            record_end = record_start + record_size
            if record_end > len(data):
                raise ValueError(f"truncated {record_type!r} record at 0x{offset:x}")
            offset = record_end

            if record_type == b"LAND":
                for kind, value in subrecords(data, record_start, record_end):
                    if kind == b"INTV" and len(value) >= LAND_GRID.size:
                        grid = LAND_GRID.unpack_from(value)
                        if grid in targets:
                            lands.add(grid)
                        break
                continue

            if record_type != b"CELL":
                record_id: str | None = None
                model: str | None = None
                for kind, value in subrecords(data, record_start, record_end):
                    if kind == b"NAME" and record_id is None:
                        record_id = text(value)
                    elif kind == b"MODL" and model is None:
                        model = text(value)
                if record_id:
                    definitions[record_id.casefold()] = {
                        "record_type": record_type.decode("ascii", errors="replace"),
                        "model": model or "",
                    }
                continue

            cell_name = ""
            cell_flags: int | None = None
            grid: tuple[int, int] | None = None
            current: dict[str, object] | None = None
            references: list[dict[str, object]] = []
            for kind, value in subrecords(data, record_start, record_end):
                if kind == b"FRMR":
                    if current is not None:
                        references.append(current)
                    current = {"refnum": struct.unpack_from("<I", value)[0]}
                elif kind == b"NAME":
                    if current is None and not cell_name:
                        cell_name = text(value)
                    elif current is not None and "id" not in current:
                        current["id"] = text(value)
                elif current is None and kind == b"DATA" and len(value) >= CELL_DATA.size:
                    cell_flags, grid_x, grid_y = CELL_DATA.unpack_from(value)
                    grid = (grid_x, grid_y)
                elif current is not None and kind == b"DATA" and len(value) == PLACEMENT.size:
                    px, py, pz, rx, ry, rz = PLACEMENT.unpack(value)
                    current["position"] = [px, py, pz]
                    current["rotation"] = [rx, ry, rz]
                elif current is not None and kind == b"XSCL" and len(value) == 4:
                    current["scale"] = struct.unpack("<f", value)[0]
                elif current is not None and kind == b"DELE":
                    current["deleted"] = True
            if current is not None:
                references.append(current)
            if cell_flags is None or cell_flags & 0x01 or grid not in targets:
                continue
            if grid in cells:
                raise ValueError(f"duplicate exterior CELL {grid}")
            resolved: list[dict[str, object]] = []
            for reference in references:
                if "id" not in reference or "position" not in reference:
                    continue
                definition = definitions.get(str(reference["id"]).casefold(), {})
                resolved.append({**reference, **definition})
            resolved.sort(
                key=lambda value: (
                    float(value["position"][0]),
                    float(value["position"][1]),
                    str(value["id"]).casefold(),
                    int(value["refnum"]),
                )
            )
            type_counts = Counter(
                str(reference.get("record_type", "unknown")) for reference in resolved
            )
            cells[grid] = {
                "name": cell_name,
                "flags": cell_flags,
                "record_flags": record_flags,
                "reference_count": len(resolved),
                "record_type_counts": dict(sorted(type_counts.items())),
                "references": resolved,
            }

    serialized_cells: dict[str, object] = {}
    for grid in sorted(targets):
        cell = cells.get(grid)
        serialized_cells[f"{grid[0]},{grid[1]}"] = {
            "cell_present": cell is not None,
            "land_present": grid in lands,
            **(cell or {}),
        }
    return {
        "schema_version": 1,
        "source_name": path.name,
        "source_bytes": path.stat().st_size,
        "source_sha256": sha256_file(path),
        "center_grid": list(center),
        "radius": radius,
        "cells": serialized_cells,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("master", type=Path)
    parser.add_argument("grid_x", type=int)
    parser.add_argument("grid_y", type=int)
    parser.add_argument("--radius", type=int, default=0)
    args = parser.parse_args()
    if args.radius < 0:
        parser.error("--radius must be non-negative")
    result = inspect_exterior(
        args.master.resolve(strict=True), (args.grid_x, args.grid_y), args.radius
    )
    print(json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True))
    center = result["cells"][f"{args.grid_x},{args.grid_y}"]
    return 0 if center["cell_present"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

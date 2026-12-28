#!/usr/bin/env python3
"""Count file extensions in a legal TES3 GOTY data tree without extraction."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path


ARCHIVE_NAMES = ("Morrowind.bsa", "Tribunal.bsa", "Bloodmoon.bsa")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def extension(name: str) -> str:
    return Path(name).suffix.lower()


def read_tes3_bsa_names(path: Path) -> list[str]:
    archive_size = path.stat().st_size
    with path.open("rb") as stream:
        header = stream.read(12)
        if len(header) != 12:
            raise ValueError(f"{path}: truncated TES3 BSA header")
        magic, directory_size, file_count = struct.unpack("<III", header)
        if magic != 0x100:
            raise ValueError(f"{path}: unsupported BSA magic 0x{magic:08x}")
        if file_count * 21 > archive_size - 12:
            raise ValueError(f"{path}: impossible file count {file_count}")
        if directory_size < 12 * file_count:
            raise ValueError(f"{path}: directory is smaller than its tables")
        if directory_size + 8 * file_count > archive_size - 12:
            raise ValueError(f"{path}: directory and hash table exceed archive")

        records_data = stream.read(8 * file_count)
        name_offsets_data = stream.read(4 * file_count)
        if len(records_data) != 8 * file_count:
            raise ValueError(f"{path}: truncated size/offset table")
        if len(name_offsets_data) != 4 * file_count:
            raise ValueError(f"{path}: truncated name-offset table")

        records = struct.iter_unpack("<II", records_data)
        name_offsets = struct.unpack(f"<{file_count}I", name_offsets_data)
        name_buffer_size = directory_size - 12 * file_count
        name_buffer = stream.read(name_buffer_size)
        if len(name_buffer) != name_buffer_size:
            raise ValueError(f"{path}: truncated name buffer")

        file_data_offset = 12 + directory_size + 8 * file_count
        names: list[str] = []
        for index, ((file_size, relative_offset), name_offset) in enumerate(
            zip(records, name_offsets, strict=True)
        ):
            if file_data_offset + relative_offset + file_size > archive_size:
                raise ValueError(f"{path}: entry {index} exceeds archive")
            if name_offset >= len(name_buffer):
                raise ValueError(f"{path}: entry {index} name offset is invalid")
            name_end = name_buffer.find(b"\0", name_offset)
            if name_end < 0:
                raise ValueError(f"{path}: entry {index} name is unterminated")
            names.append(name_buffer[name_offset:name_end].decode("cp1252"))

    return names


def sorted_counts(names: list[str]) -> dict[str, int]:
    counts = Counter(extension(name) for name in names)
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def audit(data_files: Path) -> dict[str, object]:
    data_files = data_files.resolve(strict=True)
    if not data_files.is_dir():
        raise ValueError(f"not a directory: {data_files}")

    aggregate_archive_names: list[str] = []
    archives: list[dict[str, object]] = []
    for archive_name in ARCHIVE_NAMES:
        archive_path = data_files / archive_name
        if not archive_path.is_file():
            raise ValueError(f"missing GOTY archive: {archive_path}")
        names = read_tes3_bsa_names(archive_path)
        aggregate_archive_names.extend(names)
        archives.append(
            {
                "name": archive_name,
                "bytes": archive_path.stat().st_size,
                "sha256": sha256(archive_path),
                "entries": len(names),
                "extensions": sorted_counts(names),
            }
        )

    loose_paths = [path for path in data_files.rglob("*") if path.is_file()]
    loose_names = [str(path.relative_to(data_files)) for path in loose_paths]
    relevant = (".bmp", ".dae", ".dds", ".jpeg", ".jpg", ".osg", ".osgb",
                ".osgt", ".osgx", ".png", ".tga", ".ttf")
    aggregate_counts = Counter(extension(name) for name in aggregate_archive_names)
    aggregate_counts.update(extension(name) for name in loose_names)

    return {
        "schema_version": 1,
        "scope": "TES3 GOTY BSA directory tables and loose files; no extraction",
        "data_files_path_included": False,
        "archives": archives,
        "archive_aggregate": {
            "entries": len(aggregate_archive_names),
            "extensions": sorted_counts(aggregate_archive_names),
        },
        "loose": {
            "entries": len(loose_names),
            "extensions": sorted_counts(loose_names),
        },
        "osg_relevant_aggregate": {
            item: aggregate_counts[item] for item in relevant
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data_files", type=Path, help="Morrowind Data Files directory")
    args = parser.parse_args()
    print(json.dumps(audit(args.data_files), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

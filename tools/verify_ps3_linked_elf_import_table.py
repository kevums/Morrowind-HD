#!/usr/bin/env python3
"""Verify the PSL1GHT import table in a linked PS3 ELF.

The repository's SELF pipeline must run ``sprxlinker`` after ``ppu-strip``.
Without that step the ELF can still be converted to an EBOOT, but every
``.lib.stub`` import count remains zero and the process branches into invalid
instructions before ``main`` on RPCS3 and physical hardware.
"""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path


class ElfImportTableError(ValueError):
    """Raised when an ELF cannot satisfy the linked PS3 import contract."""


def _unpack_from(fmt: str, data: bytes, offset: int) -> tuple[int, ...]:
    size = struct.calcsize(fmt)
    if offset < 0 or offset + size > len(data):
        raise ElfImportTableError("ELF structure extends beyond the file")
    return struct.unpack_from(fmt, data, offset)


def inspect_linked_elf(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ElfImportTableError("not an ELF file")
    if data[4] != 2 or data[5] != 2:
        raise ElfImportTableError("expected a 64-bit big-endian PS3 ELF")

    osabi = data[7]
    section_offset = _unpack_from(">Q", data, 40)[0]
    section_entry_size = _unpack_from(">H", data, 58)[0]
    section_count = _unpack_from(">H", data, 60)[0]
    string_section_index = _unpack_from(">H", data, 62)[0]
    if section_entry_size < 64 or section_count == 0:
        raise ElfImportTableError("ELF has no usable section table")
    if string_section_index >= section_count:
        raise ElfImportTableError("invalid section-name string table index")

    sections: list[dict[str, int | str]] = []
    for index in range(section_count):
        offset = section_offset + index * section_entry_size
        name_offset, section_type = _unpack_from(">II", data, offset)
        address, file_offset, size = _unpack_from(">QQQ", data, offset + 16)
        sections.append(
            {
                "index": index,
                "name_offset": name_offset,
                "type": section_type,
                "address": address,
                "offset": file_offset,
                "size": size,
            }
        )

    strings = sections[string_section_index]
    strings_start = int(strings["offset"])
    strings_end = strings_start + int(strings["size"])
    if strings_end > len(data):
        raise ElfImportTableError("section-name string table extends beyond the file")
    string_data = data[strings_start:strings_end]
    for section in sections:
        start = int(section["name_offset"])
        if start >= len(string_data):
            raise ElfImportTableError("invalid section name offset")
        end = string_data.find(b"\0", start)
        if end < 0:
            raise ElfImportTableError("unterminated section name")
        section["name"] = string_data[start:end].decode("ascii", errors="strict")

    by_name = {str(section["name"]): section for section in sections}
    required = (".lib.stub", ".rodata.sceFNID", ".data.sceFStub")
    missing = [name for name in required if name not in by_name]
    if missing:
        raise ElfImportTableError(f"missing required sections: {', '.join(missing)}")

    stub = by_name[".lib.stub"]
    stub_start = int(stub["offset"])
    stub_end = stub_start + int(stub["size"])
    if stub_end > len(data):
        raise ElfImportTableError(".lib.stub extends beyond the file")
    cursor = stub_start
    import_counts: list[int] = []
    entry_sizes: list[int] = []
    while cursor < stub_end:
        entry_size = data[cursor]
        if entry_size < 8 or cursor + entry_size > stub_end:
            raise ElfImportTableError("invalid .lib.stub entry size")
        import_counts.append(_unpack_from(">H", data, cursor + 6)[0])
        entry_sizes.append(entry_size)
        cursor += entry_size
    if cursor != stub_end:
        raise ElfImportTableError(".lib.stub entries do not cover the section")

    fnid_bytes = int(by_name[".rodata.sceFNID"]["size"])
    fstub_bytes = int(by_name[".data.sceFStub"]["size"])
    import_bytes = sum(import_counts) * 4
    checks = {
        "ps3_osabi": osabi == 0x66,
        "stub_entries_present": bool(import_counts),
        "all_import_counts_nonzero": bool(import_counts)
        and all(count > 0 for count in import_counts),
        "fnid_bytes_match_import_counts": fnid_bytes == import_bytes,
        "fstub_bytes_match_import_counts": fstub_bytes == import_bytes,
    }
    return {
        "schema_version": 1,
        "path": str(path),
        "bytes": len(data),
        "osabi": osabi,
        "stub_entry_sizes": entry_sizes,
        "import_counts": import_counts,
        "import_count_total": sum(import_counts),
        "fnid_bytes": fnid_bytes,
        "fstub_bytes": fstub_bytes,
        "checks": checks,
        "passed": all(checks.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("elf", type=Path)
    parser.add_argument(
        "--expected-counts",
        help="comma-separated exact per-library import counts",
    )
    args = parser.parse_args()
    try:
        result = inspect_linked_elf(args.elf)
        if args.expected_counts is not None:
            expected = [int(value) for value in args.expected_counts.split(",")]
            result["expected_import_counts"] = expected
            result["checks"]["import_counts_exact"] = (
                result["import_counts"] == expected
            )
            result["passed"] = all(result["checks"].values())
    except (ElfImportTableError, OSError) as error:
        result = {
            "schema_version": 1,
            "path": str(args.elf),
            "passed": False,
            "error": str(error),
        }
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

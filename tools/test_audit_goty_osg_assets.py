#!/usr/bin/env python3
"""Unit tests for the read-only TES3 BSA asset inventory."""

from __future__ import annotations

import struct
import tempfile
import unittest
from pathlib import Path

import audit_goty_osg_assets as audit_tool


def write_bsa(path: Path, entries: list[tuple[str, bytes]]) -> None:
    name_buffer = b""
    name_offsets: list[int] = []
    records: list[tuple[int, int]] = []
    data = b""
    for name, payload in entries:
        name_offsets.append(len(name_buffer))
        name_buffer += name.encode("cp1252") + b"\0"
        records.append((len(payload), len(data)))
        data += payload

    file_count = len(entries)
    directory_size = 12 * file_count + len(name_buffer)
    encoded = struct.pack("<III", 0x100, directory_size, file_count)
    encoded += b"".join(struct.pack("<II", *record) for record in records)
    encoded += struct.pack(f"<{file_count}I", *name_offsets)
    encoded += name_buffer
    encoded += bytes(8 * file_count)  # Name hashes are not needed for inventory.
    encoded += data
    path.write_bytes(encoded)


class AuditGotyOsgAssetsTest(unittest.TestCase):
    def test_reads_names_without_extracting_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            archive = Path(temp_dir) / "fixture.bsa"
            write_bsa(
                archive,
                [
                    (r"textures\foo.dds", b"dds"),
                    (r"meshes\foo.nif", b"nif-data"),
                    (r"textures\legacy.TGA", b"tga"),
                ],
            )
            names = audit_tool.read_tes3_bsa_names(archive)

        self.assertEqual(
            names,
            [r"textures\foo.dds", r"meshes\foo.nif", r"textures\legacy.TGA"],
        )
        self.assertEqual(
            audit_tool.sorted_counts(names),
            {".dds": 1, ".nif": 1, ".tga": 1},
        )

    def test_rejects_entry_outside_archive(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            archive = Path(temp_dir) / "bad.bsa"
            write_bsa(archive, [(r"textures\bad.dds", b"x")])
            encoded = bytearray(archive.read_bytes())
            struct.pack_into("<I", encoded, 16, 0x7FFFFFFF)
            archive.write_bytes(encoded)

            with self.assertRaisesRegex(ValueError, "exceeds archive"):
                audit_tool.read_tes3_bsa_names(archive)


if __name__ == "__main__":
    unittest.main()

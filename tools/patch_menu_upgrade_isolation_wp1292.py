#!/usr/bin/env python3
"""Isolate WP1291 menu boot from legacy installed chargen sentinels."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
from pathlib import Path

EXPECTED_INPUT_SHA256 = "2e220064a392748ea2f80ec305c1324a98be275e8db3592cc4d468f23d9ff703"
LEGACY_ROUTE_NAMES = (
    "wp1052-canonical-new-game.enabled",
    "wp1054-canonical-name-commit.enabled",
    "wp1055-canonical-race-traversal.enabled",
    "wp1059-canonical-race-selection.enabled",
    "wp1061-canonical-class-choice.enabled",
    "wp1181-canonical-chargen-completion.enabled",
    "wp1182-post-chargen-visible-ui.enabled",
)
PREFIX = "/dev_hdd0/game/OMWP00010/USRDIR/openmw/"


def replacements():
    # Import the established complete list of state/log names, not its patcher.
    from patch_wp1287_linked_menu_logging_wp1291 import REPLACEMENTS

    result = [(new, new.replace("1291", "1292"), count) for _, new, count in REPLACEMENTS]
    result.extend((PREFIX + name, PREFIX + name.removesuffix("enabled") + "w1292of", 1)
                  for name in LEGACY_ROUTE_NAMES)
    return tuple(result)


def executable_ranges(data: bytes):
    if data[:6] != b"\x7fELF\x02\x02":
        raise ValueError("expected a big-endian ELF64 image")
    offset = struct.unpack_from(">Q", data, 40)[0]
    size, count = struct.unpack_from(">HH", data, 58)
    if size != 64 or not count or offset + size * count > len(data):
        raise ValueError("invalid ELF64 section table")
    ranges = []
    for i in range(count):
        section = struct.unpack_from(">IIQQQQIIQQ", data, offset + i * size)
        flags, start, length = section[2], section[4], section[5]
        if flags & 4:  # SHF_EXECINSTR
            if start + length > len(data):
                raise ValueError("executable section exceeds file")
            ranges.append((start, start + length))
    if not ranges:
        raise ValueError("missing executable sections")
    return ranges


def patch(data: bytes):
    if hashlib.sha256(data).hexdigest() != EXPECTED_INPUT_SHA256:
        raise ValueError("WP1291 linked ELF identity drifted")
    original = data
    code_ranges = executable_ranges(data)
    records = []
    for old_text, new_text, count in replacements():
        old, new = old_text.encode("ascii"), new_text.encode("ascii")
        if len(old) != len(new) or data.count(old + b"\0") != count or new in data:
            raise ValueError(f"unexpected replacement shape: {old_text}")
        offsets = []
        start = 0
        for _ in range(count):
            start = data.index(old + b"\0", start)
            if any(start < end and start + len(old) > begin for begin, end in code_ranges):
                raise ValueError(f"replacement overlaps executable code: {old_text}")
            offsets.append(start)
            start += len(old)
        data = data.replace(old + b"\0", new + b"\0")
        records.append({"old": old_text, "new": new_text, "offsets": offsets})
    if len(data) != len(original) or any(data[a:b] != original[a:b] for a, b in code_ranges):
        raise AssertionError("ELF layout or executable code changed")
    for name in LEGACY_ROUTE_NAMES:
        if (PREFIX + name).encode("ascii") in data:
            raise AssertionError(f"legacy route remains: {name}")
    return data, records, code_ranges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.report.exists():
        raise FileExistsError("refusing to overwrite WP1292 artifacts")
    data, records, code_ranges = patch(args.input.read_bytes())
    result = {
        "work_package": "WP-1292-MENU-UPGRADE-ISOLATION",
        "source_sha256": EXPECTED_INPUT_SHA256,
        "linked_sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data), "code_bytes_changed": False, "layout_changed": False,
        "executable_sections_verified": len(code_ranges), "replacements": records,
        "legacy_route_names": list(LEGACY_ROUTE_NAMES),
        "owner_files_deleted": False, "physical_ps3_evidence": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(data)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Independently reconstruct every hardware string edit and verify game code."""
import argparse
import hashlib
import json
from pathlib import Path
import re

import prepare_nearby_hardware_wp1343 as hardware
from patch_menu_upgrade_isolation_wp1292 import executable_ranges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output must be new')
    native = hardware.ROOT / 'artifacts/diagnostics/wp1343-menu-isolated-hardware-nativepack-v1'
    report = json.loads((native / 'boot-isolation.json').read_bytes())
    original = (hardware.NATIVE / 'openmw-wp1342-v1-linked.elf').read_bytes()
    isolated = (native / 'openmw-wp1343-hardware-linked.elf').read_bytes()
    assert hashlib.sha256(original).hexdigest() == hardware.LINKED_SHA
    assert hashlib.sha256(isolated).hexdigest() == report['linked_sha256']
    reconstructed = original
    for change in report['replacements']:
        old = change['old'].encode() + b'\0'
        new = change['new'].encode() + b'\0'
        assert len(old) == len(new)
        assert [m.start() for m in re.finditer(re.escape(old), reconstructed)] == change['offsets']
        reconstructed = reconstructed.replace(old, new)
    assert reconstructed == isolated
    code = executable_ranges(original)
    assert len(original) == len(isolated) and all(original[s:e] == isolated[s:e] for s, e in code)
    assert b'OPENMWPS3-W1343\0' in isolated and b'OPENMWPS3-INPUT\0' not in isolated
    assert (hardware.PREFIX + 'session-mode.txt').encode() + b'\0' not in isolated
    for name in hardware.EXCLUDED:
        assert (hardware.PREFIX + name).encode() + b'\0' not in isolated
    result = dict(work_package='WP-1343', passed=True, source_sha256=hardware.LINKED_SHA,
        isolated_sha256=report['linked_sha256'], isolation_exact=True,
        executable_sections_unchanged=len(code), replacement_strings=len(report['replacements']),
        compiled_probe_count=report['compiled_absolute_probe_count'])
    hardware.write_json(args.output, result)
    print(json.dumps(result))


if __name__ == '__main__':
    main()

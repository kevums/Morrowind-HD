#!/usr/bin/env python3
"""Independently reconstruct the combined candidate's fixed-length boot isolation."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
import prepare_preview_hardware_wp1369 as hardware
from verify_restoration_manifest_wp1316 import digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists()
    native=hardware.ROOT/'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1'
    report=json.loads((native/'boot-isolation.json').read_bytes())
    audit=json.loads((hardware.ROOT/'reports/renderer/wp1368-opaque-preview-native-audit-v2.json').read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256']==report['native_identity_sha256']
    prior=json.loads((hardware.BASE_NATIVE/'boot-isolation.json').read_bytes())
    linked=hardware.NATIVE/'openmw-wp1368-v1-linked.elf'
    seals=dict(line.split('  ',1)[::-1] for line in (hardware.NATIVE/'SHA256SUMS').read_text().splitlines())
    original=linked.read_bytes()
    assert digest(linked)==seals[str(linked)]==report['source_sha256']
    isolated=(native/'openmw-wp1369-hardware-linked.elf').read_bytes()
    assert hashlib.sha256(isolated).hexdigest()==report['linked_sha256']
    assert len(report['replacements'])==len(prior['replacements'])==152
    reconstructed=original
    for change,old_change in zip(report['replacements'],prior['replacements']):
        assert change['old']==old_change['old'] and change['new']==old_change['new'].replace('1353','1369')
        old,new=change['old'].encode()+b'\0',change['new'].encode()+b'\0'
        assert len(old)==len(new)
        assert [m.start() for m in re.finditer(re.escape(old),reconstructed)]==change['offsets']
        reconstructed=reconstructed.replace(old,new)
    assert reconstructed==isolated
    code=executable_ranges(original)
    assert len(code)==5 and len(original)==len(isolated) and all(original[s:e]==isolated[s:e] for s,e in code)
    assert b'OPENMWPS3-W1369\0' in isolated and b'OPENMWPS3-INPUT\0' not in isolated
    assert (hardware.PREFIX+'session-mode.txt').encode()+b'\0' not in isolated
    for name in hardware.EXCLUDED:
        assert (hardware.PREFIX+name).encode()+b'\0' not in isolated
    result=dict(work_package='WP-1369',passed=True,source_sha256=digest(linked),
        isolated_sha256=report['linked_sha256'],isolation_exact=True,executable_sections_unchanged=5,
        replacement_strings=152,compiled_probe_count=report['compiled_absolute_probe_count'],
        native_identity_sha256=report['native_identity_sha256'],physical_ps3_evidence=False)
    hardware.write_json(args.output,result)
    print('WP1369_ISOLATION_RECHECK_PASS strings=152 code_sections_unchanged=5')


if __name__=='__main__':
    main()

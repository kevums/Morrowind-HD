#!/usr/bin/env python3
"""Reconstruct every boot-isolation edit and verify unchanged executable code."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
ROOT = Path(__file__).resolve().parents[1]
def digest(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    source = ROOT / 'artifacts/diagnostics/wp1403-composition-order-nativepack-v1'
    isolated = ROOT / 'artifacts/diagnostics/wp1403-composition-order-isolated-nativepack-v1'
    audit = json.loads((ROOT / 'reports/renderer/wp1403-composition-order-native-audit-v1.json').read_bytes())
    report = json.loads((isolated / 'boot-isolation.json').read_bytes())
    prior = json.loads((ROOT / 'artifacts/diagnostics/wp1369-preview-isolated-nativepack-v1/boot-isolation.json').read_bytes())
    assert audit['verification_passed'] and audit['native_identity_sha256'] == report['native_identity_sha256']
    assert digest(source / 'candidate-identity.json') == report['native_identity_sha256']
    linked = source / 'openmw-wp1403-v1-linked.elf'
    original = linked.read_bytes()
    assert digest(linked) == report['source_sha256'] == audit['linked_sha256']
    result_bytes = (isolated / 'openmw-wp1403-runtime-linked.elf').read_bytes()
    assert hashlib.sha256(result_bytes).hexdigest() == report['linked_sha256']
    assert len(report['replacements']) == len(prior['replacements']) == 152
    reconstructed = original
    code = executable_ranges(original)
    for change, old_change in zip(report['replacements'], prior['replacements']):
        assert change['old'] == old_change['old']
        assert change['new'] == old_change['new'].replace('1369', '1403')
        old, new = change['old'].encode() + b'\0', change['new'].encode() + b'\0'
        assert len(old) == len(new) and old != new
        assert [m.start() for m in re.finditer(re.escape(old), reconstructed)] == change['offsets']
        assert all(not (offset < end and offset + len(old) > start)
            for offset in change['offsets'] for start, end in code)
        reconstructed = reconstructed.replace(old, new)
    assert reconstructed == result_bytes and len(original) == len(result_bytes)
    assert len(code) == 5 and all(original[start:end] == result_bytes[start:end] for start, end in code)
    assert b'OPENMWPS3-W1403\0' in result_bytes and b'OPENMWPS3-INPUT\0' not in result_bytes
    pattern = rb'/dev_hdd0/game/OMWP00010/USRDIR/openmw/wp[0-9]+[-a-zA-Z0-9_]*\.enabled(?=\x00)'
    compiled_probes = set(re.findall(pattern, original))
    retained_probes = set(re.findall(pattern, result_bytes))
    disabled_probes = {change['old'].encode() for change in prior['replacements']}
    assert len(compiled_probes) == 148
    assert retained_probes == compiled_probes - disabled_probes
    assert report['allowed_packaged_sentinels'] == prior['allowed_packaged_sentinels']
    assert all(path.decode().rsplit('/', 1)[1] in prior['allowed_packaged_sentinels']
        for path in retained_probes)
    for name in ('openmw_ps3_w1372_rsx_wait_trace.txt', 'openmw_ps3_w1374_gpu_progress.txt', 'openmw_ps3_w1375_new_game_trace.txt', 'openmw_ps3_w1402_cell_load_trace.txt'):
        assert ('/dev_hdd0/tmp/' + name).encode() + b'\0' in result_bytes
    result = dict(work_package='WP-1403-COMPOSITION-ORDER', passed=True, source_sha256=digest(linked),
        isolated_sha256=report['linked_sha256'], isolation_exact=True, executable_sections_unchanged=5,
        replacement_strings=152, compiled_probe_count=148,
        retained_allowed_compiled_probes=sorted(path.decode() for path in retained_probes),
        native_identity_sha256=report['native_identity_sha256'], physical_ps3_evidence=False)
    args.output.write_bytes((json.dumps(result, indent=2) + '\n').encode())
    print('WP1403_COMPOSITION_ORDER_ISOLATION_RECHECK_PASS strings=152 code_sections_unchanged=5')


if __name__ == '__main__':
    main()

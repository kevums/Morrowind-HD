#!/usr/bin/env python3
"""Apply the verified WP1353 boot isolation to an SDL-only WP1356 candidate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil

from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from verify_restoration_manifest_wp1316 import digest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/diagnostics/wp1353-nearby-hardware-menu-save-safe'
BASE_MANIFEST = '74f276e65d3717110f4c4b45ff36f8c2cd4fc19aa714a57f9d8c3ea2ed11c181'
BASE_NATIVE = ROOT / 'artifacts/diagnostics/wp1353-menu-isolated-hardware-nativepack-v1'
NATIVE = ROOT / 'artifacts/diagnostics/wp1356-osk-focus-nativepack-v1'


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['isolate', 'stage'])
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--isolated-native', type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    if out.exists(): parser.error('Output must be new')
    assert digest(BASE / 'PAYLOAD-SHA256SUMS') == BASE_MANIFEST
    identity = json.loads((NATIVE / 'candidate-identity.json').read_bytes())
    assert identity['work_package'] == 'WP-1356' and identity['link_passed'] and identity['inputs_unchanged']
    assert identity['sdl_control_reproduced'] and identity['controller_reconnect_retained']
    assert identity['sdl_replaced_members'] == ['SDL_PSL1GHTevents.o']
    assert len(identity['units']) == 34 and not identity['production_baseline_promoted']
    if args.action == 'isolate':
        linked = NATIVE / 'openmw-wp1356-v1-linked.elf'
        seals = dict(line.split('  ', 1)[::-1] for line in (NATIVE / 'SHA256SUMS').read_text().splitlines())
        assert digest(linked) == seals[str(linked)]
        boot = json.loads((BASE_NATIVE / 'boot-isolation.json').read_bytes())
        before = linked.read_bytes()
        after = before
        code = executable_ranges(before)
        replacements = []
        for change in boot['replacements']:
            old, new = change['old'].encode() + b'\0', change['new'].encode() + b'\0'
            assert len(old) == len(new) and old != new and new not in after
            offsets = [m.start() for m in re.finditer(re.escape(old), after)]
            assert len(offsets) == len(change['offsets'])
            assert all(not (offset < b and offset + len(old) > a) for offset in offsets for a, b in code)
            after = after.replace(old, new)
            replacements.append(dict(old=change['old'], new=change['new'], offsets=offsets))
        assert len(after) == len(before) and len(code) == 5
        assert all(before[a:b] == after[a:b] for a, b in code)
        out.mkdir(parents=True)
        (out / 'openmw-wp1356-isolated-linked.elf').write_bytes(after)
        boot.update(work_package='WP-1356-RUNTIME-ISOLATION', source_sha256=digest(linked),
            linked_sha256=hashlib.sha256(after).hexdigest(), bytes=len(after), replacements=replacements,
            native_identity_sha256=digest(NATIVE / 'candidate-identity.json'),
            reused_wp1353_test_profile=True, ordinary_chargen_accepted=False)
        write(out / 'boot-isolation.json', boot)
        print('WP1356_ISOLATION_PASS strings=%d code_sections_unchanged=%d' % (len(replacements), len(code)))
        return
    assert args.isolated_native is not None
    native = args.isolated_native.resolve(strict=True)
    boot = json.loads((native / 'boot-isolation.json').read_bytes())
    assert digest(native / 'openmw-wp1356-isolated-linked.elf') == boot['linked_sha256']
    seals = dict(line.split('  ', 1)[::-1] for line in (native / 'SHA256SUMS').read_text().splitlines())
    assert digest(native / 'EBOOT.BIN') == seals[str(native / 'EBOOT.BIN')]
    rows = []
    for row in (BASE / 'PAYLOAD-SHA256SUMS').read_text().splitlines():
        h, rel = row.split('  ./', 1)
        path = Path(rel)
        assert not path.is_absolute() and '..' not in path.parts
        assert digest(BASE / 'stage' / path) == h
        destination = out / 'stage' / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(BASE / 'stage' / path, destination)
        rows.append(path)
    assert len(rows) == 398
    shutil.copyfile(native / 'EBOOT.BIN', out / 'stage/USRDIR/EBOOT.BIN')
    manifest = out / 'PAYLOAD-SHA256SUMS'
    manifest.write_text(''.join(digest(out / 'stage' / p) + '  ./' + p.as_posix() + '\n' for p in rows))
    stage = json.loads((BASE / 'result.json').read_bytes())
    stage.update(work_package='WP-1356-OSK-RUNTIME', eboot_sha256=digest(native / 'EBOOT.BIN'),
        linked_sha256=boot['linked_sha256'], eboot_bytes=(native / 'EBOOT.BIN').stat().st_size,
        payload_manifest_sha256=digest(manifest), source_manifest_sha256=BASE_MANIFEST,
        native_identity_sha256=digest(NATIVE / 'candidate-identity.json'),
        changed_payloads=['USRDIR/EBOOT.BIN'], reused_wp1353_test_profile=True,
        ordinary_chargen_accepted=False, production_baseline_promoted=False)
    write(out / 'result.json', stage)
    print('WP1356_STAGE_PASS payloads=398 changed_payloads=1')


if __name__ == '__main__': main()

#!/usr/bin/env python3
"""Independently audit the SDL-only native candidate and menu-isolated test stage."""
import argparse
import json
from pathlib import Path
import re

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_osk_focus_wp1356 import SDL_ARCHIVE, SDL_SHA
from patch_menu_upgrade_isolation_wp1292 import executable_ranges
from prepare_global_map_image_wp1355 import BASELINE, BASELINE_SHA
from prepare_osk_focus_wp1356 import candidate
from prepare_osk_runtime_wp1356 import BASE, BASE_MANIFEST, BASE_NATIVE, NATIVE, ROOT
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p
    def read(path, expected=None): return json.loads(check(path, expected).read_bytes())
    baseline = read(BASELINE, BASELINE_SHA)
    native = read(NATIVE / 'candidate-identity.json')
    assert native['work_package'] == 'WP-1356' and native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('link_passed', 'inputs_unchanged', 'sdl_control_reproduced', 'controller_reconnect_retained'))
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    assert native['units'] == baseline['units'] and len(native['units']) == 34
    assert native['engine_applied_copies'] == baseline['engine_applied_copies']
    assert native['protected_original_sha256'] == baseline['protected_original_sha256']
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    source = read(native['source_manifest'], native['source_manifest_sha256'])
    original = check(source['original_source'], source['source_sha256'])
    modified = check(source['candidate_source'], source['candidate_sha256'])
    assert candidate(original.read_text()) == modified.read_text()
    host = read(native['host_result'], native['host_result_sha256'])
    assert host['passed'] and len(host['variants']['candidate']['cases']) == 13
    assert all(host['variants']['candidate']['cases'].values())
    for label in ('control', 'candidate'):
        row = native['sdl_objects'][label]
        obj = check(row['path'], row['sha256'])
        check(str(obj) + '.d', row['dependency_file_sha256'])
        for p, h in native['sdl_dependency_sha256'][label].items(): check(p, h)
    old = archive_members(check(SDL_ARCHIVE, SDL_SHA))
    name = 'SDL_PSL1GHTevents.o'
    assert len(old) == 148 and [h for n, h in old if n == name] == [native['sdl_objects']['control']['sha256']]
    assert native['sdl_replaced_members'] == [name] and native['sdl_retained_members'] == 147
    new_archive = check(native['sdl_archive'], native['sdl_archive_sha256'])
    assert archive_members(new_archive) == [(n, native['sdl_objects']['candidate']['sha256'] if n == name else h) for n, h in old]
    command = list(baseline['link_command'])
    replace_link_input(command, SDL_ARCHIVE, new_archive)
    assert len(native['archives']) == len(baseline['archives']) == 3
    for before, after in zip(baseline['archives'], native['archives']):
        assert before['original'] == after['original'] and before['sha256'] == after['sha256']
        assert after['baseline_reproduced_exactly'] and after['ordered_members_verified']
        replace_link_input(command, Path(before['path']), Path(after['path']))
    raw = check(NATIVE / 'openmw-wp1356-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command']
    isolated = ROOT / 'artifacts/diagnostics/wp1356-osk-isolated-nativepack-v1'
    for directory in (NATIVE, isolated):
        check(directory / 'SHA256SUMS')
        for line in (directory / 'SHA256SUMS').read_text().splitlines():
            h, p = line.split('  ', 1); check(p, h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 2 and all(row['passed'] and row['import_count_total'] == 585 for row in imports)
    restored = read(NATIVE / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    boot = read(isolated / 'boot-isolation.json')
    previous = read(BASE_NATIVE / 'boot-isolation.json')
    before = check(NATIVE / 'openmw-wp1356-v1-linked.elf', boot['source_sha256']).read_bytes()
    after = check(isolated / 'openmw-wp1356-isolated-linked.elf', boot['linked_sha256']).read_bytes()
    reconstructed = before
    assert len(boot['replacements']) == len(previous['replacements']) == 152
    for change, previous_change in zip(boot['replacements'], previous['replacements']):
        assert (change['old'], change['new']) == (previous_change['old'], previous_change['new'])
        old, new = change['old'].encode() + b'\0', change['new'].encode() + b'\0'
        assert len(old) == len(new)
        assert [m.start() for m in re.finditer(re.escape(old), reconstructed)] == change['offsets']
        reconstructed = reconstructed.replace(old, new)
    assert reconstructed == after and len(after) == len(before)
    code = executable_ranges(before)
    assert len(code) == 5 and all(before[a:b] == after[a:b] for a, b in code)
    stage = ROOT / 'artifacts/diagnostics/wp1356-osk-menu-runtime-source-v1'
    info = read(stage / 'result.json')
    check(BASE / 'PAYLOAD-SHA256SUMS', BASE_MANIFEST)
    baseline_rows = dict(row.split('  ./', 1)[::-1] for row in (BASE / 'PAYLOAD-SHA256SUMS').read_text().splitlines())
    check(stage / 'PAYLOAD-SHA256SUMS', info['payload_manifest_sha256'])
    rows = dict(row.split('  ./', 1)[::-1] for row in (stage / 'PAYLOAD-SHA256SUMS').read_text().splitlines())
    assert rows.keys() == baseline_rows.keys() and len(rows) == 398
    assert {p for p in rows if rows[p] != baseline_rows[p]} == {'USRDIR/EBOOT.BIN'}
    for rel, h in rows.items(): check(stage / 'stage' / rel, h)
    assert info['eboot_sha256'] == digest(isolated / 'EBOOT.BIN')
    for path in ('tools/prepare_osk_runtime_wp1356.py', 'scripts/finalize-osk-runtime-wp1356.sh'):
        check(ROOT / path)
    check(__file__)
    report = dict(work_package='WP-1356', verification_passed=True, files_rehashed=len(checked),
        native_identity_sha256=digest(NATIVE / 'candidate-identity.json'),
        sdl_object_reproduced=True, sdl_members_changed=1, sdl_members_retained=147,
        game_objects_retained=34, protected_originals_unchanged=45, payload_files=398,
        isolated_eboot_sha256=info['eboot_sha256'], changed_payloads=['USRDIR/EBOOT.BIN'],
        code_sections_unchanged_by_isolation=5, valid_imports=585,
        ordinary_chargen_accepted=False, physical_ps3_evidence=False,
        production_baseline_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print('WP1356_NATIVE_AUDIT_PASS files=%d sdl_changed=1 sdl_retained=147 game_retained=34' % len(checked))


if __name__ == '__main__': main()

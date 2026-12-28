#!/usr/bin/env python3
"""Verify the complete WP1375 link, retained archives, imports and restoration."""
import argparse
import json
from pathlib import Path
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input
from control_new_game_units_wp1375 import BASE, BASE_SHA, ROOT, SOURCE, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        value = checked.get(str(path)) or digest(path)
        assert expected is None or value == expected, str(path)
        checked[str(path)] = value
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    base = read(BASE, BASE_SHA)
    previous_audit = read(ROOT/'reports/renderer/wp1374-first-frame-native-audit-v1.json')
    assert previous_audit['verification_passed'] and previous_audit['native_identity_sha256'] == BASE_SHA
    for p, h in previous_audit['checked_files_sha256'].items(): watch(p, h)
    native = read(args.native)
    assert native['work_package'] == 'WP-1375' and native['baseline_sha256'] == BASE_SHA
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    audit = read(native['object_audit'], native['object_audit_sha256'])
    assert audit['verification_passed'] and audit['compiler_result_sha256'] == native['compiler_result_sha256']
    for p, h in audit['checked_files_sha256'].items(): watch(p, h)
    assert native['diagnostic_only'] and native['link_passed']
    assert all(native[k] for k in ('original_consumers_reproduced','all_consumers_compiled','source_restored','inputs_unchanged'))
    assert not native['changed_inputs'] and not native['runtime_tested'] and not native['hardware_freeze_resolved']
    assert not native['production_baseline_promoted'] and not native['hardware_package_promoted']
    assert native['rebuilt_game_objects'] == 4 and native['retained_game_objects'] == 37
    assert native['units'] == compiled['units'] and native['objects'] == compiled['objects']
    for p, h in native['watched_input_sha256'].items(): watch(p, h)
    for p, h in native['protected_original_sha256'].items(): watch(p, h)
    for key in ('source_identity','source_identity_sha256','retained_ui_header_manifest',
        'retained_ui_header_manifest_sha256','sdl_archive','sdl_archive_sha256',
        'sdl_replaced_members','sdl_retained_members','controller_reconnect_retained'):
        assert native[key] == base[key]
    old_manifest = read(base['source_manifest'], base['source_manifest_sha256'])
    root_controls = dict(base['retained_root_controls'])
    for row in old_manifest['files']:
        root_controls[str((ROOT/row['relative']).resolve())] = dict(path=row['candidate'],sha256=row['candidate_sha256'])
    assert native['retained_root_controls'] == root_controls
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    engine_controls = dict(base['engine_applied_copies'])
    for row in manifest['files']:
        engine_controls[str(SOURCE/row['relative'])] = dict(path=row['candidate'],sha256=row['candidate_sha256'])
    assert native['engine_applied_copies'] == engine_controls
    for row in list(root_controls.values()) + list(engine_controls.values()): watch(row['path'], row['sha256'])
    current = {u['target']:u for u in native['units']}
    changed = set(native['objects'])
    previous = {u['target']:u for u in base['units']}
    assert len(current) == 41 and len(changed) == 4
    assert all(current[t] == previous[t] for t in set(current)-changed)
    assert len(native['archives']) == len(base['archives']) == 3
    command = list(base['link_command'])
    for old, new in zip(base['archives'], native['archives']):
        assert new['original'] == old['original'] and new['member_count'] == old['member_count']
        assert new['ordered_members_verified'] and new['control_reproduced_exactly']
        assert new['control_sha256'] == old['sha256']
        replacements = sorted(Path(u['candidate_object']).name for u in current.values() if u['archive'] == new['original'])
        assert new['replaced_members'] == replacements
        unchanged = not any(current[t]['archive'] == new['original'] for t in changed)
        assert new['baseline_reproduced_exactly'] == unchanged
        if unchanged: assert new['sha256'] == old['sha256']
        replace_link_input(command, Path(old['path']), Path(new['path']))
    directory = args.native.resolve().parent
    raw = watch(directory/'openmw-wp1375-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o')+1] = str(raw)
    assert command == native['link_command']
    symbols = subprocess.check_output([str(Path(command[0]).with_name('ppu-nm')), '-C', str(raw)], text=True).splitlines()
    for name in ('records','traceOpened'):
        suffix = 'OpenMWPS3::Diagnostic::newGameProgress(char const*)::'+name
        rows = [r for r in symbols if r.endswith(suffix)]
        assert rows == [native['shared_trace_symbols'][name]] and rows[0].split()[1] != 'U'
    for line in watch(directory/'SHA256SUMS').read_text().splitlines():
        value, path = line.split('  ',1); watch(path,value)
    final = watch(directory/'finalize.log').read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(line) for line in final.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(directory/'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    watch(ROOT/'scripts/build-new-game-progress-wp1375.sh'); watch(__file__)
    result = dict(work_package='WP-1375',verification_passed=True,diagnostic_only=True,
        native_identity=str(args.native.resolve()),native_identity_sha256=digest(args.native),
        rebuilt_game_objects=4,retained_game_objects=37,exact_archive_controls=3,shared_trace_state_verified=True,
        import_count=585,source_restored=True,eboot_sha256=digest(directory/'EBOOT.BIN'),
        linked_sha256=digest(directory/'openmw-wp1375-v1-linked.elf'),files_rehashed=len(checked),
        physical_ps3_evidence=False,hardware_freeze_resolved=False,runtime_tested=False,
        production_baseline_promoted=False,hardware_package_promoted=False,checked_files_sha256=checked)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print('WP1375_NATIVE_AUDIT_PASS rebuilt=4 retained=37 files='+str(len(checked)),flush=True)


if __name__ == '__main__':
    main()

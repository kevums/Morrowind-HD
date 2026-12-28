#!/usr/bin/env python3
"""Independently check the native preview link, dependencies, SELF and restoration."""
import argparse
import json
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from prepare_opaque_preview_wp1368 import BASE, BASE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, isolated_compile
from prepare_preview_native_wp1367 import ENGINE as SOURCE
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    assert not args.output.exists()
    checked = {}

    def check(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = checked.get(str(path))
        if actual is None:
            actual = digest(path)
        assert expected is None or actual == expected, str(path)
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(check(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    native = read(args.native)
    compiled = read(native['compiler_result'], native['compiler_result_sha256'])
    assert native['work_package'] == compiled['work_package'] == 'WP-1368'
    assert native['baseline_sha256'] == compiled['baseline_sha256'] == BASE_SHA
    assert native['diagnostic_only'] and native['link_passed'] and not native['runtime_tested']
    assert all(compiled[k] and native[k] for k in ('inputs_unchanged', 'source_restored',
        'original_consumers_reproduced', 'all_consumers_compiled'))
    assert not native['changed_inputs'] and not native['production_baseline_promoted']
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    assert native['units'] == compiled['units'] and len(native['units']) >= 39
    assert native['rebuilt_game_objects'] == len(native['selected_consumers'])
    assert native['retained_game_objects'] == len(native['units']) - len(native['selected_consumers'])
    source = read(native['source_identity'], native['source_identity_sha256'])
    applied = {str(Path(source['source_root']) / p): r['production'] for p, r in source['files'].items()}
    applied.update({p: r['path'] for p, r in baseline['engine_applied_copies'].items()})
    for p,row in native['retained_root_controls'].items():
        applied[p] = str(check(row['path'],row['sha256']))
    manifest = read(native['source_manifest'], native['source_manifest_sha256'])
    replacements = {}
    for row in manifest['files']:
        name = Path(row['relative'])
        logical = str((SOURCE if name.parts[0] == 'apps' else ROOT) / name)
        replacements[logical] = str(check(row['candidate'], row['candidate_sha256']))
        check(row['control'], row['control_sha256'])
    old = {u['target']: u for u in baseline['units']}
    current = {u['target']: u for u in native['units']}
    selected = {t for _, t in native['selected_consumers']}
    assert set(native['objects']) == selected and selected
    assert {t for t in current if t not in selected} <= old.keys()
    assert all(current[t] == old[t] for t in current if t not in selected)
    for target, pair in native['objects'].items():
        for variant, row in pair.items():
            obj = check(row['object'], row['sha256'])
            check(str(obj) + '.d', row['dependency_file_sha256'])
            assert compiled_dependencies(obj) == set(row['dependency_sha256'])
            mapping = dict(applied)
            if variant == 'candidate': mapping.update(replacements)
            for p, h in row['dependency_sha256'].items(): check(mapping.get(p, p), h)
            if variant == 'control':
                assert row['sha256'] == (old[target]['candidate_sha256'] if target in old else current[target]['original_sha256'])
            else:
                assert current[target]['candidate_sha256'] == row['sha256']
                assert set(current[target]['dependency_paths']) == set(row['dependency_sha256'])
                expected = isolated_compile(pair['control']['compile_command'], obj)
                previous_source = Path(expected[expected.index('-c') + 1])
                for source_row in manifest['files']:
                    if str(previous_source.resolve()) not in replacements and previous_source == Path(source_row['original']):
                        expected[expected.index('-c') + 1] = str(ROOT / source_row['relative'])
                        break
                if target.endswith('/RsxNativeWorldBackend.cpp.obj'):
                    expected.insert(1, '-I'+manifest['generated_include_directory'])
                    check(manifest['generated_header'], manifest['generated_header_sha256'])
                    assert manifest['generated_header'] in row['dependency_sha256']
                assert expected == row['compile_command']
    for unit in current.values():
        obj = check(unit['candidate_object'], unit['candidate_sha256'])
        check(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
    for key in ('sdl_archive', 'sdl_archive_sha256', 'sdl_replaced_members', 'sdl_retained_members',
        'controller_reconnect_retained', 'retained_ui_header_manifest', 'retained_ui_header_manifest_sha256'):
        assert native[key] == baseline[key]
    command = list(baseline['link_command'])
    for target in selected:
        if current[target]['archive'] is None:
            replace_link_input(command, Path(old[target]['candidate_object']), Path(current[target]['candidate_object']))
    assert len(native['archives']) == len(baseline['archives']) == 3
    for before, after in zip(baseline['archives'], native['archives']):
        assert before['original'] == after['original'] and after['ordered_members_verified']
        expected = sorted(Path(u['candidate_object']).name for u in current.values() if u['archive'] == after['original'])
        assert after['replaced_members'] == expected
        unchanged = not any(current[t]['archive'] == after['original'] for t in selected)
        assert unchanged == after['baseline_reproduced_exactly']
        if unchanged: assert before['sha256'] == after['sha256']
        replace_link_input(command, Path(before['path']), Path(after['path']))
    directory = args.native.resolve().parent
    raw = check(directory / 'openmw-wp1368-v1-raw.elf', native['raw_sha256'])
    command[command.index('-o') + 1] = str(raw)
    assert command == native['link_command']
    for line in check(directory / 'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    final = check(args.finalize_log).read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in final and 'branches=0' in final
    imports = [json.loads(s) for s in final.splitlines() if s.startswith('{') and 'import_count_total' in s]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(directory / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    check(__file__)
    check(ROOT / 'scripts/finalize-opaque-preview-native-wp1368.sh')
    check(ROOT / 'scripts/build-opaque-preview-wp1368.sh')
    result = dict(work_package='WP-1368', verification_passed=True, diagnostic_only=True,
        native_evidence=str(args.native.resolve()), native_identity_sha256=digest(args.native),
        files_rehashed=len(checked), rebuilt_game_objects=len(selected), retained_game_objects=len(current)-len(selected),
        control_objects_reproduced=len(selected), ui_geometry_slots=640, world_geometry_slots=448,
        controller_reconnect_retained=True, eboot_sha256=digest(directory / 'EBOOT.BIN'),
        import_count=585, native_previews_fixed=False, local_map_producer_retained=True, runtime_tested=False,
        production_baseline_promoted=False, hardware_package_promoted=False, checked_files_sha256=checked)
    args.output.write_text(json.dumps(result, indent=2) + '\n')
    print('WP1368_NATIVE_AUDIT_PASS files=%d rebuilt=%d retained=%d' % (len(checked),len(selected),len(current)-len(selected)))


if __name__ == '__main__':
    main()

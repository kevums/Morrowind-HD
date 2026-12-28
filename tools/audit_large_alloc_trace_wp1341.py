#!/usr/bin/env python3
"""Verify a diagnostic-only link differs from WP1339 by six allocation wrappers."""
import argparse
import json
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input
from build_large_alloc_trace_wp1341 import BASELINE, BASELINE_SHA, WRAPS, TRACE
from compile_native_world_unit_wp1317 import compiled_dependencies
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--finalize-log', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): parser.error('Output must be new')
    checked = {}
    def check(path, expected=None):
        p = Path(path).resolve(strict=True)
        h = digest(p)
        if expected is not None and h != expected: raise RuntimeError('Identity changed: ' + str(p))
        checked[str(p)] = h
        return h
    def read(path, expected=None):
        check(path, expected)
        return json.loads(Path(path).read_bytes())
    native = read(args.native)
    baseline = read(BASELINE, BASELINE_SHA)
    assert native['work_package'] == 'WP-1341' and native['diagnostic_only']
    assert native['baseline'] == str(BASELINE) and native['baseline_sha256'] == BASELINE_SHA
    assert all(native[k] for k in ('compile_passed', 'link_passed', 'inputs_unchanged', 'source_restored'))
    assert not native['changed_inputs'] and not native['production_sources_changed']
    assert native['reused_baseline_units'] == 32 and native['rebuilt_production_units'] == 0
    assert native['wrapper_symbols'] == list(WRAPS)
    assert native['protected_original_sha256'] == baseline['protected_original_sha256']
    for p, h in native['watched_input_sha256'].items(): check(p, h)
    assert len(native['protected_original_sha256']) == 40
    for p, h in native['protected_original_sha256'].items(): check(p, h)
    assert native['trace_source'] == str(TRACE)
    check(TRACE, native['trace_source_sha256'])
    obj = Path(native['diagnostic_object'])
    check(obj, native['diagnostic_object_sha256'])
    check(str(obj) + '.d', native['generated_dependencies_sha256'])
    assert compiled_dependencies(obj) == set(native['dependency_paths'])
    for u in baseline['units']:
        check(u['candidate_object'], u['candidate_sha256'])
        check(str(u['candidate_object']) + '.d', u['generated_dependencies_sha256'])
    command = list(baseline['link_command'])
    assert len(native['archives']) == len(baseline['archives']) == 3
    for old, new in zip(baseline['archives'], native['archives']):
        assert old['original'] == new['original'] and old['sha256'] == new['sha256']
        assert new['ordered_member_payloads_verified'] and new['unchanged_archive_reproduced_exactly']
        replace_link_input(command, Path(old['path']), Path(new['path']))
    raw = args.native.resolve().parent / 'openmw-wp1341-v1-raw.elf'
    command[command.index('-o') + 1] = str(raw)
    command[1:1] = [str(obj)] + ['-Wl,--wrap=' + n for n in WRAPS]
    assert native['link_command'] == command, 'Unexpected game link changes'
    check(raw, native['raw_sha256'])
    nm = Path(command[0]).with_name('ppu-nm')
    symbols = subprocess.check_output([str(nm), str(raw)], text=True)
    names = {line.split()[-1] for line in symbols.splitlines() if line.split()}
    assert all('__wrap_' + n in names for n in WRAPS), 'Missing linked wrapper'
    assert not any('__real_' + n in names for n in WRAPS), 'Unresolved linker wrapper alias'
    check(args.native.parent / 'SHA256SUMS')
    for line in (args.native.parent / 'SHA256SUMS').read_text().splitlines():
        h, p = line.split('  ', 1)
        check(p, h)
    check(args.finalize_log)
    text = args.finalize_log.read_text()
    assert 'PS3_INLINE_SAVRES_PASS' in text and 'branches=0' in text
    imports = [json.loads(line) for line in text.splitlines() if line.startswith('{') and 'import_count_total' in line]
    assert len(imports) == 1 and imports[0]['passed'] and imports[0]['import_count_total'] == 585
    restored = read(args.native.parent / 'FULL-RESTORATION-RECHECK.json')
    assert restored['passed'] and len(restored['files']) == 39
    report = dict(work_package='WP-1341', verification_passed=True, files_rehashed=len(checked),
        diagnostic_objects=1, retained_game_objects=32, reproduced_archives=3,
        protected_originals_unchanged=40, valid_imports=585, zero_inline_savres_branches=True,
        exact_baseline_link_plus_wrappers=True, wrapper_symbols=list(WRAPS),
        game_runtime_acceptance=False, physical_ps3_evidence=False, hardware_package_promoted=False,
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(report, indent=2) + '\n').encode())
    print('WP1341_NATIVE_AUDIT_PASS files=' + str(len(checked)) + ' diagnostic=1 retained=32')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Verify the actual shared trace helper and insertion-only source reconstruction."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_new_game_progress_wp1375 import BASE_SHA, HEADER, HELPER, ROOT, digest, instrument


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve()
    assert not out.exists()
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        h = digest(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h
        return path

    manifest_path = watch(args.source_root/'source-manifest.json')
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest['baseline_sha256'] == BASE_SHA and manifest['diagnostic_only']
    watch(manifest['preparer'], manifest['preparer_sha256'])
    watch(manifest['control_result'], manifest['control_result_sha256'])
    for row in manifest['files']:
        original = watch(row['control'], row['control_sha256']).read_text()
        modified = watch(row['candidate'], row['candidate_sha256']).read_text()
        assert modified == instrument(original, row['relative'])
        stripped = modified.replace(f'\n#include <{HEADER}>\n', '', 1)
        stripped = re.sub(r'^.*OPENMW_PS3_NEW_GAME_STAGE\("[a-z_]+"\);\n', '', stripped, flags=re.M)
        assert stripped == original, row['relative']
    assert watch(manifest['header']['path'], manifest['header']['sha256']).read_text() == HELPER
    out.mkdir(parents=True)
    stub = out/'include/sys/systime.h'
    stub.parent.mkdir(parents=True)
    stub.write_text('#pragma once\nlong long sysGetSystemTime();\n')
    second = out/'second.cpp'
    second.write_text(f'#include <{HEADER}>\nvoid secondTranslationUnit() {{ OPENMW_PS3_NEW_GAME_STAGE("second_translation_unit"); }}\n')
    flags = ['g++', '-std=c++20', '-O1', '-g', '-Wall', '-Wextra', '-Werror', '-pedantic',
        '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-fno-pie', '-D__PSL1GHT__',
        '-I'+str(out/'include'), '-I'+str(args.source_root.resolve()/'candidate')]
    objects = []
    for index, source in enumerate((watch(ROOT/'tests/renderer/probe_new_game_progress_wp1375.cpp'), second)):
        obj = out/(str(index)+'.o')
        subprocess.run(flags+['-MD', '-MF', str(obj)+'.d', '-c', str(source), '-o', str(obj)], check=True)
        for dependency in compiled_dependencies(obj): watch(dependency)
        watch(obj); watch(str(obj)+'.d')
        objects.append(str(obj))
    binary = out/'probe'
    subprocess.run(['g++', '-no-pie', '-fsanitize=address,undefined', *objects,
        '-Wl,--wrap=fopen', '-Wl,--wrap=fclose', '-o', str(binary)], check=True)
    watch(binary)
    expression = re.compile(r'OPENMW_PS3_NEW_GAME_PROGRESS schema=1 sequence=(\d+) stage=(\w+) sampled_us=(\d+)')
    for mode in ('normal', 'fail', 'recover'):
        target = out/(mode+'.txt')
        target.write_text('PREVIOUS_LAUNCH\n')
        result = subprocess.run([str(binary), str(target), mode], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, env=dict(os.environ, ASAN_OPTIONS='detect_leaks=1', UBSAN_OPTIONS='halt_on_error=1'))
        log = out/(mode+'.log'); log.write_text(result.stdout); watch(log)
        if result.returncode: print(result.stdout[-4000:], flush=True)
        result.check_returncode()
        assert 'WP1375_HELPER_PASS' in result.stdout
        rows = expression.findall(result.stdout)
        assert len(rows) == 96
        for index, (sequence, stage, usecs) in enumerate(rows, 1):
            assert int(sequence) == index and int(usecs) == index*100
            assert stage == ('first_translation_unit' if index % 2 else 'second_translation_unit')
        if mode != 'fail':
            file_rows = expression.findall(watch(target).read_text())
            assert file_rows == (rows[1:] if mode == 'recover' else rows[:1] + rows[2:])
            assert 'PREVIOUS_LAUNCH' not in target.read_text()
        else: assert target.read_text() == 'PREVIOUS_LAUNCH\n'
    disabled = out/'disabled.cpp'
    disabled.write_text(f'#include <{HEADER}>\nint main() {{ int calls=0; OPENMW_PS3_NEW_GAME_STAGE(++calls); return calls; }}\n')
    subprocess.run(['g++', '-std=c++20', '-Wall', '-Wextra', '-Werror',
        '-I'+str(args.source_root.resolve()/'candidate'), str(disabled), '-o', str(out/'disabled')], check=True)
    subprocess.run([str(out/'disabled')], check=True)
    for path in (disabled, out/'disabled', Path(__file__)): watch(path)
    for path, h in list(checked.items()): watch(path, h)
    report = dict(work_package='WP-1375', source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        actual_helper_tested=True, asan_ubsan_passed=True, cross_translation_unit_record_limit=96,
        open_close_failure_and_errno_preservation=True, stale_trace_replaced=True,
        first_open_failure_recovery_truncates_stale_file=True,
        non_ps3_no_op=True, source_reconstruction_passed=True, original_game_methods_executed=False,
        gpu_rendered=False, runtime_tested=False, hardware_freeze_resolved=False, checked_files_sha256=checked)
    (out/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1375_HOST_PASS asan_ubsan=1 shared_limit=96 source_reconstruction=1', flush=True)


if __name__ == '__main__':
    main()

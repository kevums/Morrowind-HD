#!/usr/bin/env python3
"""Link the separate opaque preview shader over the verified WP1368 runtime."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from prepare_opaque_preview_wp1368 import BASE, BASE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, sdk_environment
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler-result', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--archive-scratch-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    scratch_root = args.archive_scratch_root.resolve()
    assert not output.exists() and not scratch_root.exists() and output != scratch_root
    checked = {}

    def watch(path, expected=None):
        path = Path(path).resolve(strict=True)
        actual = checked.get(str(path))
        if actual is None:
            actual = digest(path)
        assert expected is None or actual == expected, str(path)
        checked[str(path)] = actual
        return path

    def read(path, expected=None):
        return json.loads(watch(path, expected).read_bytes())

    baseline = read(BASE, BASE_SHA)
    compiled = read(args.compiler_result)
    assert compiled['work_package'] == 'WP-1368' and compiled['baseline_sha256'] == BASE_SHA
    assert all(compiled[k] for k in ('original_consumers_reproduced', 'all_consumers_compiled',
        'source_restored', 'inputs_unchanged'))
    assert not compiled['changed_inputs'] and not compiled['link_passed']
    for p, h in compiled['watched_input_sha256'].items():
        watch(p, h)
    for p, h in compiled['protected_original_sha256'].items():
        watch(p, h)
    old = {(u['build'], u['target']): u for u in baseline['units']}
    current = {(u['build'], u['target']): u for u in compiled['units']}
    selected = {tuple(k) for k in compiled['selected_consumers']}
    assert len(old) == 39 and old.keys() <= current.keys() and selected <= current.keys()
    assert selected and all(k in selected for k in current.keys() - old.keys())
    assert all(current[k] == old[k] for k in current if k not in selected)
    for key, unit in current.items():
        obj = watch(unit['candidate_object'], unit['candidate_sha256'])
        watch(str(obj) + '.d', unit['generated_dependencies_sha256'])
        assert compiled_dependencies(obj) == set(unit['dependency_paths'])
        if key in selected:
            pair = compiled['objects'][unit['target']]
            expected_control = old[key]['candidate_sha256'] if key in old else unit['original_sha256']
            watch(pair['control']['object'], expected_control)
            assert pair['candidate']['sha256'] == unit['candidate_sha256']
    watch(baseline['sdl_archive'], baseline['sdl_archive_sha256'])
    watch(__file__)
    report = copy.deepcopy(compiled)
    report.update(diagnostic_only=True, compiler_result=str(args.compiler_result.resolve()),
        compiler_result_sha256=digest(args.compiler_result), rebuilt_game_objects=len(selected), retained_game_objects=len(current)-len(selected),
        archives=[], link_passed=False, native_previews_fixed=False, local_map_producer_retained=True, runtime_tested=False)
    for key in ('retained_ui_header_manifest', 'retained_ui_header_manifest_sha256', 'sdl_archive',
        'sdl_archive_sha256', 'sdl_replaced_members', 'sdl_retained_members', 'controller_reconnect_retained'):
        report[key] = copy.deepcopy(baseline[key])
    output.mkdir(parents=True)
    scratch_root.mkdir(parents=True)
    scratch = []
    try:
        command = list(baseline['link_command'])
        for key in selected:
            if current[key]['archive'] is None:
                replace_link_input(command, Path(old[key]['candidate_object']), Path(current[key]['candidate_object']))
        ar = Path(command[0]).with_name('ppu-ar')
        for previous in baseline['archives']:
            origin = watch(previous['original'])
            units = [u for u in current.values() if u['archive'] == str(origin)]
            replacements = {Path(u['candidate_object']).name: u for u in units}
            assert len(replacements) == len(units)
            members = archive_members(origin)
            for name, unit in replacements.items():
                assert [h for n, h in members if n == name] == [unit['original_sha256']]
            archive = scratch_root / Path(previous['path']).name
            shutil.copyfile(origin, archive)
            scratch.append(archive)
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in units], check=True)
            assert archive_members(archive) == [
                (n, replacements[n]['candidate_sha256'] if n in replacements else h) for n, h in members]
            unchanged = not any(current[k]['archive'] == str(origin) for k in selected)
            if unchanged:
                assert digest(archive) == previous['sha256']
            report['archives'].append(dict(original=str(origin), path=str(archive), sha256=digest(archive),
                ordered_members_verified=True, member_count=len(members), replaced_members=sorted(replacements),
                baseline_reproduced_exactly=unchanged))
            replace_link_input(command, Path(previous['path']), archive)
        raw = output / 'openmw-wp1368-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        verify(checked)
        print('WP1368_NATIVE_LINK_BEGIN rebuilt=%d retained=%d' % (len(selected),len(current)-len(selected)), flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        report.update(link_passed=True, raw_sha256=digest(raw), raw_bytes=raw.stat().st_size)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASE.parent / name, output / name)
    finally:
        report['changed_inputs'] = [p for p, h in checked.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['watched_input_sha256'] = checked
        (output / 'candidate-identity.json').write_text(json.dumps(report, indent=2) + '\n')
    assert report['inputs_unchanged']
    for path in scratch:
        assert path.parent == scratch_root
        path.unlink()
    scratch_root.rmdir()
    print('WP1368_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

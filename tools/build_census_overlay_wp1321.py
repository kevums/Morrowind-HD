#!/usr/bin/env python3
"""Reproduce WP1319, then overlay its single census consumer without rebuilding unrelated units."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import TARGET, CENSUS, consumers, compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members, check_restoration
from verify_restoration_manifest_wp1316 import digest


BASE_RAW_SHA = '171b80aabb233ffdf7bf5c4ac0278a29523c75d07c6b0508a10b3093d55a98e1'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--native-control', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--control', type=Path)
    parser.add_argument('--source-manifest', type=Path)
    args = parser.parse_args()
    if bool(args.control) != bool(args.source_manifest):
        parser.error('A candidate requires both control and source manifest')
    output = args.output_root.resolve()
    if output.exists():
        parser.error('Output directory must be new')
    baseline_path = args.baseline.resolve(strict=True)
    baseline = json.loads(baseline_path.read_bytes())
    if baseline.get('raw_sha256') != BASE_RAW_SHA or len(baseline['units']) != 16 \
            or not all(baseline.get(k) is True for k in ['all_consumers_compiled', 'link_passed', 'inputs_unchanged']):
        raise RuntimeError('Expected completed WP1319 native baseline')
    baseline_control_path = Path(baseline['control'])
    if digest(baseline_control_path) != baseline['control_sha256']:
        raise RuntimeError('WP1319 original control changed')
    baseline_control = json.loads(baseline_control_path.read_bytes())
    link_path = Path(baseline_control['link_control'])
    if digest(link_path) != baseline_control['link_control_sha256']:
        raise RuntimeError('Original exact link control changed')
    link = json.loads(link_path.read_bytes())
    if not link.get('baseline_reproduced_exactly') or not link.get('authoritative_inputs_unchanged'):
        raise RuntimeError('Missing exact original link control')
    restoration = json.loads((args.native_control / 'FULL-RESTORATION-RECHECK.json').read_bytes())
    protected = check_restoration(restoration)
    source_hashes = dict(baseline['expected_source_and_dependency_sha256'])
    census = (ROOT / CENSUS).resolve()
    if consumers(ENGINE, census) != [TARGET] or consumers(RSX, census):
        raise RuntimeError('Census compile scope is not the single engine bridge')
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if u['target'] == TARGET and Path(u['build']) == ENGINE]
    if len(selected) != 1:
        raise RuntimeError('Expected one bridge object')
    bridge = selected[0]
    expected_dependencies = set(bridge['dependency_paths'])
    baseline_bridge_sha = bridge['candidate_sha256']
    watched = {**link['explicit_input_hashes'], **protected,
               str(baseline_path): digest(baseline_path), str(baseline_control_path): digest(baseline_control_path),
               str(link_path): digest(link_path), str(Path(__file__).resolve()): digest(Path(__file__))}
    for archive in link['archives']:
        if archive.get('ordered_member_payloads_match_expected') is not True:
            raise RuntimeError('Unverified original reconstructed archive')
        watched[archive['path']] = archive['sha256']
    for build in [ENGINE, RSX]:
        for name in ['.ninja_deps', '.ninja_log', 'build.ninja']:
            watched[str(build / name)] = digest(build / name)
    for unit in units:
        path = Path(unit['candidate_object'])
        watched[str(path)] = unit['candidate_sha256']
        watched[str(path) + '.d'] = unit['generated_dependencies_sha256']
        watched[unit['original_object']] = unit['original_sha256']
        if compiled_dependencies(path) != set(unit['dependency_paths']):
            raise RuntimeError('Baseline compiled dependency closure changed')
    command = rule(ENGINE, TARGET)
    if isolated_compile(command, Path(bridge['candidate_object'])) != bridge['compile_command']:
        raise RuntimeError('Bridge compiler rule changed')
    mode = 'candidate' if args.control else 'unchanged-control'
    if args.control:
        control = json.loads(args.control.read_bytes())
        if control.get('mode') != 'unchanged-control' or not all(control.get(k) is True for k in
                ['object_reproduced_exactly', 'raw_reproduced_exactly', 'inputs_unchanged', 'link_passed']) \
                or control['baseline_sha256'] != digest(baseline_path):
            raise RuntimeError('Expected exact unchanged WP1319 overlay control')
        manifest = json.loads(args.source_manifest.read_bytes())
        if set(manifest['changed_sources']) != {CENSUS}:
            raise RuntimeError('Only the census source may change')
        expected_census = manifest['changed_sources'][CENSUS]
        if expected_census == source_hashes[str(census)]:
            raise RuntimeError('Candidate census is unchanged')
        source_hashes[str(census)] = expected_census
        for raw_path, sha in manifest['additional_dependencies'].items():
            path = Path(raw_path).resolve(strict=True)
            if str(path) != raw_path or raw_path in expected_dependencies:
                raise RuntimeError('Additional dependency is not a new canonical path')
            # Existing pinned headers only; never use this as an unreviewed source-change escape.
            if raw_path in source_hashes and source_hashes[raw_path] != sha:
                raise RuntimeError('A previously pinned dependency changed')
            source_hashes[raw_path] = sha
            expected_dependencies.add(raw_path)
        watched[str(args.control.resolve())] = digest(args.control)
        watched[str(args.source_manifest.resolve())] = digest(args.source_manifest)
    watched.update(source_hashes)
    verify(watched)
    output.mkdir(parents=True)
    obj = output / 'OsgNativeWorldBridge.cpp.obj'
    command = isolated_compile(command, obj)
    report = {'work_package': 'WP-1321', 'mode': mode, 'baseline': str(baseline_path),
              'baseline_sha256': digest(baseline_path), 'control': str(args.control) if args.control else None,
              'control_sha256': digest(args.control) if args.control else None,
              'source_manifest': str(args.source_manifest) if args.source_manifest else None,
              'source_manifest_sha256': digest(args.source_manifest) if args.source_manifest else None,
              'expected_source_and_dependency_sha256': source_hashes, 'compiled_targets': [TARGET],
              'reused_baseline_units': 15, 'compile_command': command, 'object': str(obj),
              'expected_dependencies': sorted(expected_dependencies), 'baseline_object_sha256': baseline_bridge_sha,
              'object_reproduced_exactly': False, 'raw_reproduced_exactly': False,
              'link_passed': False, 'inputs_unchanged': False, 'archives': [], 'hardware_package_promoted': False}
    temporary_archives = []
    try:
        print('WP1321_COMPILE_BEGIN mode=' + mode, flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        actual = compiled_dependencies(obj)
        if actual != expected_dependencies:
            raise RuntimeError('Compiler dependency mismatch: extra=' + str(actual - expected_dependencies)
                               + ' missing=' + str(expected_dependencies - actual))
        object_sha = digest(obj)
        report['object_sha256'] = object_sha
        report['generated_dependencies_sha256'] = digest(Path(str(obj) + '.d'))
        report['object_reproduced_exactly'] = object_sha == baseline_bridge_sha
        if report['object_reproduced_exactly'] != (mode == 'unchanged-control'):
            raise RuntimeError('Unexpected bridge object equality')
        bridge['candidate_object'] = str(obj)
        bridge['candidate_sha256'] = object_sha
        watched[str(obj)] = object_sha
        watched[str(obj) + '.d'] = report['generated_dependencies_sha256']
        verify(watched)
        command = list(link['control_link_command'])
        for original in sorted({u['archive'] for u in units if u['archive']}):
            source = Path(original)
            replacements = [u for u in units if u['archive'] == original]
            original_members = archive_members(source)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            if len(changed) != len(replacements):
                raise RuntimeError('Duplicate replacement archive member')
            for name, unit in changed.items():
                if [sha for member, sha in original_members if member == name] != [unit['original_sha256']]:
                    raise RuntimeError('Original archive member identity drifted')
            archive = output / (('rsx-' if Path(replacements[0]['build']) == RSX else 'engine-') + source.name)
            shutil.copyfile(source, archive)
            temporary_archives.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            expected = [(name, changed[name]['candidate_sha256'] if name in changed else sha)
                        for name, sha in original_members]
            if archive_members(archive) != expected:
                raise RuntimeError('Unintended archive member change')
            record = {'original': original, 'candidate': str(archive), 'sha256': digest(archive),
                      'replaced_members': sorted(changed), 'ordered_member_payloads_verified': True}
            report['archives'].append(record)
            watched[str(archive)] = record['sha256']
            replace_link_input(command, source, archive)
        for unit in units:
            if not unit['archive']:
                replace_link_input(command, Path(unit['original_object']), Path(unit['candidate_object']))
        raw = output / 'openmw-wp1321-v1-raw.elf'
        if command.count('-o') != 1:
            raise RuntimeError('Unexpected executable output rule')
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        print('WP1321_LINK_BEGIN mode=' + mode, flush=True)
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        report['raw_sha256'] = digest(raw)
        report['raw_reproduced_exactly'] = report['raw_sha256'] == BASE_RAW_SHA
        if report['raw_reproduced_exactly'] != (mode == 'unchanged-control'):
            raise RuntimeError('Unexpected executable equality')
        for name in ['PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS']:
            shutil.copyfile(args.native_control / name, output / name)
        report['link_passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, sha in watched.items() if digest(Path(p)) != sha]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'overlay-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed during production')
    for archive in temporary_archives:
        archive.unlink()
    if mode == 'unchanged-control':
        raw.unlink()
    print('WP1321_OVERLAY_PASS mode=' + mode + ' raw_sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

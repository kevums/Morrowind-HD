#!/usr/bin/env python3
"""Reproduce the retained WP1319 link, then compile every affected native consumer in isolation."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, PROBES, recorded_dependencies, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members, check_restoration
from verify_restoration_manifest_wp1316 import digest

CHANGED = {'platform/ps3/osg/' + name for name in (
    'OsgFiniteShaderSink.cpp', 'OsgNativeResourceSink.cpp', 'OsgNearbyRenderCensus.hpp',
    'OsgProgramPermutation.hpp', 'OsgRenderLeafBridge.cpp', 'OsgRenderLeafBridge.hpp', 'OsgResourceLowering.cpp')}
CHANGED.add('platform/ps3/shader_pack/ShaderPermutationCatalog.hpp')
ADDED = {'platform/ps3/osg/OsgConstantDiffuse.hpp'}
BASE_RAW_SHA = '171b80aabb233ffdf7bf5c4ac0278a29523c75d07c6b0508a10b3093d55a98e1'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--source-manifest', type=Path, required=True)
    p.add_argument('--native-control', type=Path, required=True)
    p.add_argument('--output-root', type=Path, required=True)
    args = p.parse_args()
    output = args.output_root.resolve()
    if output.exists():
        p.error('Output must be new')
    baseline_path, manifest_path = args.baseline.resolve(strict=True), args.source_manifest.resolve(strict=True)
    baseline = json.loads(baseline_path.read_bytes())
    declared = json.loads(manifest_path.read_bytes())['source_sha256']
    if set(declared) != CHANGED | ADDED:
        raise RuntimeError('Unreviewed changed/new native source scope')
    if baseline['raw_sha256'] != BASE_RAW_SHA or len(baseline['units']) != 16 \
            or not all(baseline.get(k) is True for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged')):
        raise RuntimeError('Expected completed WP1319 baseline')
    control_path = Path(baseline['control'])
    if digest(control_path) != baseline['control_sha256']:
        raise RuntimeError('Baseline compiler control changed')
    control = json.loads(control_path.read_bytes())
    link_path = Path(control['link_control'])
    if digest(link_path) != control['link_control_sha256'] or not control['all_controls_reproduced_exactly']:
        raise RuntimeError('Expected exact original object and link controls')
    link = json.loads(link_path.read_bytes())
    if not link['baseline_reproduced_exactly'] or not link['authoritative_inputs_unchanged']:
        raise RuntimeError('Invalid original link control')
    protected = check_restoration(json.loads((args.native_control / 'FULL-RESTORATION-RECHECK.json').read_bytes()))
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    for relative in CHANGED:
        absolute = str((ROOT / relative).resolve())
        if absolute not in expected or expected[absolute] == declared[relative]:
            raise RuntimeError('Expected a change from the reviewed baseline: ' + relative)
        expected[absolute] = declared[relative]
    for relative in ADDED:
        absolute = str((ROOT / relative).resolve())
        if absolute in expected:
            raise RuntimeError('Added source already existed in baseline closure')
        expected[absolute] = declared[relative]
    watched = {**control['watched_input_sha256'], **expected, **protected,
               str(baseline_path): digest(baseline_path), str(control_path): digest(control_path),
               str(link_path): digest(link_path), str(manifest_path): digest(manifest_path)}
    for name in ('build_untextured_candidate_wp1322.py', 'build_additive_fog_candidate_wp1319.py',
                 'compile_native_world_unit_wp1317.py', 'control_additive_fog_units_wp1319.py',
                 'relink_scene_heap_census_wp1313.py', 'reproduce_native_link_wp1316.py',
                 'verify_restoration_manifest_wp1316.py'):
        path = ROOT / 'tools' / name
        watched[str(path)] = digest(path)
    for archive in link['archives']:
        if not archive['ordered_member_payloads_match_expected']:
            raise RuntimeError('Unverified reconstructed OSG archive')
        watched[archive['path']] = archive['sha256']
    units = baseline['units']
    known = {(u['build'], u['target']) for u in units}
    affected_paths = {str((ROOT / rel).resolve()) for rel in CHANGED}
    consumers = {}
    for build in (ENGINE, RSX):
        records = recorded_dependencies(build)
        affected = sorted(t for t, d in records.items() if affected_paths.intersection(d['paths']))
        unknown = [t for t in affected if (str(build), t) not in known and not (build == RSX and t in PROBES)]
        if unknown or any(not records[t]['valid'] for t in affected):
            raise RuntimeError('Unreviewed or stale affected consumer: ' + str(unknown))
        consumers[str(build)] = affected
    for u in units:
        watched[u['candidate_object']] = u['candidate_sha256']
        watched[u['candidate_object'] + '.d'] = u['generated_dependencies_sha256']
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(Path(u['candidate_object'])) != set(u['dependency_paths']):
            raise RuntimeError('Baseline object dependency closure changed')
        if isolated_compile(rule(Path(u['build']), u['target']), Path(u['candidate_object'])) != u['compile_command']:
            raise RuntimeError('Original compiler rule changed')
    verify(watched)
    output.mkdir(parents=True)
    report = {'work_package': 'WP-1322', 'baseline': str(baseline_path), 'baseline_sha256': digest(baseline_path),
              'source_manifest': str(manifest_path), 'source_manifest_sha256': digest(manifest_path),
              'expected_source_and_dependency_sha256': expected, 'affected_consumers': consumers,
              'control_raw_reproduced_exactly': False, 'preflight': [], 'units': [], 'archives': [],
              'all_consumers_compiled': False, 'link_passed': False, 'inputs_unchanged': False,
              'hardware_package_promoted': False}
    scratch_archives = []

    def assemble(selected, kind):
        command = list(link['control_link_command'])
        for original in sorted({u['archive'] for u in selected if u['archive']}):
            source = Path(original)
            replacements = [u for u in selected if u['archive'] == original]
            old_members = archive_members(source)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            if len(changed) != len(replacements):
                raise RuntimeError('Duplicate replacement member')
            for member, u in changed.items():
                if [h for n, h in old_members if n == member] != [u['original_sha256']]:
                    raise RuntimeError('Original member identity changed')
            archive = output / (kind + '-' + ('rsx-' if Path(replacements[0]['build']) == RSX else 'engine-') + source.name)
            shutil.copyfile(source, archive)
            scratch_archives.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in old_members]:
                raise RuntimeError('Unintended archive member change')
            watched[str(archive)] = digest(archive)
            report['archives'].append({'kind': kind, 'original': original, 'path': str(archive),
                'sha256': digest(archive), 'ordered_member_payloads_verified': True, 'replaced_members': sorted(changed)})
            replace_link_input(command, source, archive)
        for u in selected:
            if not u['archive']:
                replace_link_input(command, Path(u['original_object']), Path(u['candidate_object']))
        return command

    def run_link(command, raw):
        command[command.index('-o') + 1] = str(raw)
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        return digest(raw)

    try:
        command = assemble(units, 'control')
        control_raw = output / 'control-raw.elf'
        report['control_link_command'] = command
        actual = run_link(command, control_raw)
        if actual != BASE_RAW_SHA:
            raise RuntimeError('Retained baseline no longer reproduces the exact raw executable')
        report['control_raw_reproduced_exactly'] = True
        report['control_raw_sha256'] = actual
        control_raw.unlink()
        print('WP1322_BASELINE_LINK_EXACT sha256=' + actual, flush=True)
        # -M (not -MM) includes the SDK/OSG system headers also recorded by
        # the real -MD compilation. Every dependency must have a pinned hash.
        for i, old in enumerate(units):
            directory = output / 'objects' / str(i)
            directory.mkdir(parents=True)
            obj = directory / Path(old['candidate_object']).name
            command = isolated_compile(rule(Path(old['build']), old['target']), obj)
            preflight_obj = directory / 'dependency-only.o'
            preflight = isolated_compile(rule(Path(old['build']), old['target']), preflight_obj)
            if preflight.count('-MD') != 1:
                raise RuntimeError('Expected one native dependency flag')
            preflight[preflight.index('-MD')] = '-M'
            subprocess.run(preflight, cwd=old['build'], env=sdk_environment(preflight), check=True)
            dependencies = compiled_dependencies(preflight_obj)
            if not dependencies <= set(expected):
                raise RuntimeError('Unpinned dependency additions: ' + str(dependencies - set(expected)))
            report['preflight'].append({'target': old['target'], 'dependencies': sorted(dependencies),
                'dependency_file_sha256': digest(Path(str(preflight_obj) + '.d'))})
            verify(watched)
            print('WP1322_NATIVE_COMPILE_BEGIN index=' + str(i) + ' target=' + old['target'], flush=True)
            subprocess.run(command, cwd=old['build'], env=sdk_environment(command), check=True)
            if compiled_dependencies(obj) != dependencies:
                raise RuntimeError('Compiler dependencies differ from pinned preflight')
            unit = copy.deepcopy(old)
            unit.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                dependency_paths=sorted(dependencies), generated_dependency_closure_matched=True,
                generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
            report['units'].append(unit)
            watched[str(obj)] = unit['candidate_sha256']
            watched[str(obj) + '.d'] = unit['generated_dependencies_sha256']
            print('WP1322_NATIVE_COMPILE_PASS index=' + str(i), flush=True)
        report['all_consumers_compiled'] = True
        verify(watched)
        command = assemble(report['units'], 'candidate')
        raw = output / 'openmw-wp1322-v1-raw.elf'
        report['link_command'] = command
        report['raw_sha256'] = run_link(command, raw)
        report['raw_bytes'] = raw.stat().st_size
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(args.native_control / name, output / name)
        report['link_passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed')
    for archive in scratch_archives:
        archive.unlink()
    print('WP1322_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

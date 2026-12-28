#!/usr/bin/env python3
"""Compile every color-mask and capture-format consumer against the verified WP1324 native baseline."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members, check_restoration
from verify_restoration_manifest_wp1316 import digest

CHANGED = {'platform/ps3/renderer/NativeWorldBackend.hpp', 'platform/ps3/osg/OsgRenderLeafBridge.hpp',
           'platform/ps3/osg/OsgRenderLeafBridge.cpp', 'platform/ps3/osg/OsgNativeResourceSink.cpp',
           'platform/ps3/osg/OsgNearbyRenderCensus.hpp', 'platform/ps3/renderer/NativeWorldCaptureFormat.hpp',
           'platform/ps3/renderer/NativeWorldCaptureReplay.hpp', 'platform/ps3/renderer/NativeWorldCaptureReplay.cpp',
           'platform/ps3/rsx/RsxNativeWorldBackend.cpp'}
ADDED = {'platform/ps3/renderer/NativeColorWriteMask.hpp'}
TARGETS = {'GameShellBootstrap.cpp.obj', 'OsgFiniteShaderSink.cpp.obj', 'OsgMyGuiBridge.cpp.obj',
           'OsgNativeResourceSink.cpp.obj', 'OsgNativeShadowHandoff.cpp.obj', 'OsgNativeWorldBridge.cpp.obj',
           'OsgRenderLeafBridge.cpp.obj', 'OsgResourceLowering.cpp.obj', 'myguirendermanager.cpp.obj',
           'mwshadowtechnique.cpp.obj', 'LegacyGlRsxCommandSink.cpp.obj', 'RsxNativeWorldBackend.cpp.obj',
           'RsxRenderDevice.cpp.obj', 'NativeWorldCaptureReplay.cpp.obj'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--expected-baseline-raw-sha256', required=True)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--native-control', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists():
        parser.error('Output must be new')
    baseline_path = args.baseline.resolve(strict=True)
    baseline = json.loads(baseline_path.read_bytes())
    if baseline.get('work_package') != 'WP-1324' or len(baseline['units']) != 16 \
            or baseline.get('raw_sha256') != args.expected_baseline_raw_sha256 \
            or not all(baseline.get(k) is True for k in (
                'all_consumers_compiled', 'link_passed', 'inputs_unchanged')):
        raise RuntimeError('Expected completed WP1324 native baseline')
    raw = baseline_path.parent / 'openmw-wp1324-v1-raw.elf'
    if digest(raw) != baseline['raw_sha256']:
        raise RuntimeError('Baseline raw executable changed')
    parent_path = Path(baseline['baseline'])
    if digest(parent_path) != baseline['baseline_sha256']:
        raise RuntimeError('WP1323 parent identity changed')
    parent = json.loads(parent_path.read_bytes())
    if parent.get('work_package') != 'WP-1323':
        raise RuntimeError('Expected verified color-guard parent')
    ancestor_path = Path(parent['baseline'])
    if digest(ancestor_path) != parent['baseline_sha256']:
        raise RuntimeError('WP1322 ancestor identity changed')
    ancestor = json.loads(ancestor_path.read_bytes())
    if ancestor.get('work_package') != 'WP-1322' or ancestor.get('control_raw_reproduced_exactly') is not True:
        raise RuntimeError('Missing exact original raw control')
    previous_path = Path(ancestor['baseline'])
    if digest(previous_path) != ancestor['baseline_sha256']:
        raise RuntimeError('WP1319 baseline identity changed')
    previous = json.loads(previous_path.read_bytes())
    control_path = Path(previous['control'])
    if digest(control_path) != previous['control_sha256']:
        raise RuntimeError('Original object control changed')
    control = json.loads(control_path.read_bytes())
    link_path = Path(control['link_control'])
    if digest(link_path) != control['link_control_sha256']:
        raise RuntimeError('Exact original link control changed')
    link = json.loads(link_path.read_bytes())
    manifest_path = args.source_manifest.resolve(strict=True)
    declared = json.loads(manifest_path.read_bytes())['source_sha256']
    if set(declared) != CHANGED | ADDED:
        raise RuntimeError('Unexpected color-mask implementation scope')
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    for relative in CHANGED:
        path = str((ROOT / relative).resolve())
        if path not in expected or expected[path] == declared[relative]:
            raise RuntimeError('Expected reviewed change: ' + relative)
        expected[path] = declared[relative]
    for relative in ADDED:
        path = str((ROOT / relative).resolve())
        if path in expected:
            raise RuntimeError('New color-mask header already present')
        expected[path] = declared[relative]
    protected = check_restoration(json.loads((args.native_control / 'FULL-RESTORATION-RECHECK.json').read_bytes()))
    watched = {**control['watched_input_sha256'], **expected, **protected}
    for p in (baseline_path, raw, parent_path, ancestor_path, previous_path, control_path, link_path, manifest_path,
              Path(baseline['source_manifest']), Path(__file__).resolve()):
        watched[str(p)] = digest(p)
    if digest(Path(baseline['source_manifest'])) != baseline['source_manifest_sha256']:
        raise RuntimeError('Historical WP1324 source manifest changed')
    for archive in link['archives']:
        if not archive['ordered_member_payloads_match_expected']:
            raise RuntimeError('Unverified reconstructed OSG archive')
        watched[archive['path']] = archive['sha256']
    units = copy.deepcopy(baseline['units'])
    affected_paths = {str((ROOT / p).resolve()) for p in CHANGED}
    selected = [u for u in units if affected_paths.intersection(u['dependency_paths'])]
    if len(selected) != 14 or {Path(u['candidate_object']).name for u in selected} != TARGETS:
        raise RuntimeError('Unexpected actual compiler consumers of the color-mask change')
    for u in units:
        watched[u['candidate_object']] = u['candidate_sha256']
        watched[u['candidate_object'] + '.d'] = u['generated_dependencies_sha256']
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(Path(u['candidate_object'])) != set(u['dependency_paths']):
            raise RuntimeError('Recorded actual baseline dependency closure changed')
        if isolated_compile(rule(Path(u['build']), u['target']), Path(u['candidate_object'])) != u['compile_command']:
            raise RuntimeError('Original native compiler command changed')
    verify(watched)
    output.mkdir(parents=True)
    report = {'work_package': 'WP-1325', 'baseline': str(baseline_path), 'baseline_sha256': digest(baseline_path),
        'source_manifest': str(manifest_path), 'source_manifest_sha256': digest(manifest_path),
        'expected_source_and_dependency_sha256': expected, 'compiled_targets': [], 'reused_baseline_units': 2,
        'units': units, 'archives': [], 'all_consumers_compiled': False, 'link_passed': False,
        'inputs_unchanged': False, 'hardware_package_promoted': False}
    scratch = []
    try:
        for i, u in enumerate(selected):
            directory = output / 'objects' / str(i)
            directory.mkdir(parents=True)
            obj = directory / Path(u['candidate_object']).name
            build = Path(u['build'])
            command = isolated_compile(rule(build, u['target']), obj)
            dep_obj = directory / 'dependency-only.o'
            preflight = isolated_compile(rule(build, u['target']), dep_obj)
            if preflight.count('-MD') != 1:
                raise RuntimeError('Expected native dependency flag')
            preflight[preflight.index('-MD')] = '-M'
            subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
            dependencies = compiled_dependencies(dep_obj)
            if not {str((ROOT / p).resolve()) for p in ADDED} <= dependencies:
                raise RuntimeError('Expected color-mask header in each recompiled consumer')
            if not dependencies <= set(expected):
                raise RuntimeError('Unpinned compiler dependency: ' + str(dependencies - set(expected)))
            print('WP1325_NATIVE_COMPILE_BEGIN index=' + str(i) + ' target=' + u['target'], flush=True)
            subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
            if compiled_dependencies(obj) != dependencies:
                raise RuntimeError('Actual compiler dependencies differ from pinned preflight')
            u.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                dependency_paths=sorted(dependencies), generated_dependency_closure_matched=True,
                generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
            watched[str(obj)] = u['candidate_sha256']
            watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
            report['compiled_targets'].append(u['target'])
            print('WP1325_NATIVE_COMPILE_PASS index=' + str(i), flush=True)
        report['all_consumers_compiled'] = True
        verify(watched)
        command = list(link['control_link_command'])
        for original in sorted({u['archive'] for u in units if u['archive']}):
            source = Path(original)
            replacements = [u for u in units if u['archive'] == original]
            old_members = archive_members(source)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            if len(changed) != len(replacements):
                raise RuntimeError('Duplicate archive replacement member')
            for n, u in changed.items():
                if [h for name, h in old_members if name == n] != [u['original_sha256']]:
                    raise RuntimeError('Original member changed')
            archive = output / (('rsx-' if Path(replacements[0]['build']) == RSX else 'engine-') + source.name)
            shutil.copyfile(source, archive)
            scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in old_members]:
                raise RuntimeError('Unintended archive member change')
            watched[str(archive)] = digest(archive)
            report['archives'].append({'original': original, 'path': str(archive), 'sha256': digest(archive),
                'ordered_member_payloads_verified': True, 'replaced_members': sorted(changed)})
            replace_link_input(command, source, archive)
        for u in units:
            if not u['archive']:
                replace_link_input(command, Path(u['original_object']), Path(u['candidate_object']))
        raw = output / 'openmw-wp1325-v1-raw.elf'
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        report.update(raw_sha256=digest(raw), raw_bytes=raw.stat().st_size, link_passed=True)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(args.native_control / name, output / name)
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed')
    for archive in scratch:
        archive.unlink()
    print('WP1325_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

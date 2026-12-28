#!/usr/bin/env python3
"""Build selective unused native-cache reclamation on the verified WP1339 game."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from engine_source_transaction_wp1330 import EngineSourceTransaction
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from plan_first_person_native_build_wp1329 import baseline_and_link
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE = ROOT / 'artifacts/diagnostics/wp1339-uniform-query-nativepack-v1/candidate-identity.json'
BASELINE_SHA = '0b9eec6b109db4a8cf815f68cd31ca9681e306e345721a2a273142623b89357a'
CHANGED = {'platform/ps3/osg/OsgNativeWorldBridge.cpp', 'platform/ps3/osg/OsgNativeWorldBridge.hpp', 'platform/ps3/osg/OsgNativeResourceSink.hpp', 'platform/ps3/osg/OsgNativeResourceSink.cpp', 'platform/ps3/osg/NativeResourcePrune.hpp'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1339 baseline identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    if len(baseline['units']) != 32 or not all(baseline[k] for k in
            ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored')):
        raise RuntimeError('Expected complete WP1339 native baseline')
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    if manifest['work_package'] != 'WP-1340': raise RuntimeError('Unexpected work package')
    if set(manifest['source_sha256']) != CHANGED: raise RuntimeError('Unexpected scope changes')
    changed_paths = {str((ROOT / name).resolve()) for name in CHANGED}
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    for name, h in manifest['source_sha256'].items():
        path = str((ROOT / name).resolve())
        if path in expected:
            if expected[path] != manifest['before_source_sha256'].get(name) or expected[path] == h:
                raise RuntimeError('Changed source baseline mismatch: ' + name)
        elif name in manifest['before_source_sha256']:
            raise RuntimeError('Unexpected preexisting source dependency')
        expected[path] = h
    source_path = Path(baseline['source_identity'])
    if digest(source_path) != baseline['source_identity_sha256']: raise RuntimeError('Production source identity changed')
    source = json.loads(source_path.read_bytes())
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name, row in source['files'].items()}
    engine_applied = copy.deepcopy(baseline['engine_applied_copies'])
    engine_path = str(Path(source['source_root']) / manifest['engine_source'])
    if expected[engine_path] != manifest['engine_before_sha256']:
        raise RuntimeError('Scene production baseline changed')
    engine_candidate = ROOT / manifest['candidate_snapshot_root'] / manifest['engine_source']
    if digest(engine_candidate) != manifest['engine_candidate_sha256']:
        raise RuntimeError('Scene candidate snapshot changed')
    engine_applied[engine_path] = dict(path=str(engine_candidate), sha256=digest(engine_candidate))
    applied.update(engine_applied)
    expected[engine_path] = digest(engine_candidate)
    changed_paths.add(engine_path)
    _, link, watched = baseline_and_link()
    watched.update(source['input_sha256'])
    for p, h in expected.items():
        if p in applied:
            if applied[p]['sha256'] != h: raise RuntimeError('Applied source mapping changed')
            watched[applied[p]['path']] = h
        else: watched[p] = h
    for p, h in baseline['protected_original_sha256'].items(): watched[p] = h
    for a in link['archives']:
        if not a['ordered_member_payloads_match_expected']: raise RuntimeError('Unverified OSG archive')
        watched[a['path']] = a['sha256']
    watched.update({str(BASELINE): BASELINE_SHA, str(source_path): baseline['source_identity_sha256'],
        str(BASELINE.parent / 'openmw-wp1339-v1-raw.elf'): baseline['raw_sha256'],
        str(manifest_path): digest(manifest_path), str(Path(__file__).resolve()): digest(Path(__file__).resolve())})
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if changed_paths.intersection(u['dependency_paths'])]
    expected_consumers = {'OsgNativeResourceSink.cpp.obj', 'OsgNativeWorldBridge.cpp.obj', 'renderingmanager.cpp.obj', 'scene.cpp.obj'}
    if {Path(u['target']).name for u in selected} != expected_consumers or len(selected) != 4:
        raise RuntimeError('Unexpected unused cache consumers')

    previous_units = {u['target']: copy.deepcopy(u) for u in units}
    for u in units:
        obj = Path(u['candidate_object'])
        watched[str(obj)] = u['candidate_sha256']
        watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(obj) != set(u['dependency_paths']) \
                or isolated_compile(rule(Path(u['build']), u['target']), obj) != u['compile_command']:
            raise RuntimeError('Retained native rule or dependencies changed')
    watched[str(ROOT / manifest['patch'])] = manifest['patch_sha256']
    verify(watched)
    output.mkdir(parents=True)
    report = dict(work_package=manifest['work_package'], baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        source_identity=str(source_path), source_identity_sha256=digest(source_path),
        engine_applied_copies=engine_applied, expected_source_and_dependency_sha256=expected,
        protected_original_sha256=baseline['protected_original_sha256'],
        units=units, archives=[], compiled_targets=[], reused_baseline_units=28,
        all_consumers_compiled=False, link_passed=False, inputs_unchanged=False, source_restored=False,
        engine_source_overlays_applied=True, hardware_package_promoted=False)
    scratch = []
    try:
        transaction = EngineSourceTransaction(source_path)
        with transaction:
            originals = {p: Path(p).read_bytes() for p in engine_applied}
            try:
                for p, row in engine_applied.items(): shutil.copyfile(row['path'], p)
                report['added_dependencies'] = {}
                for u in selected:
                    obj = output / Path(u['candidate_object']).name
                    build = Path(u['build'])
                    command = isolated_compile(rule(build, u['target']), obj)
                    preflight_obj = output / ('dependency-' + obj.name + '.o')
                    preflight = isolated_compile(rule(build, u['target']), preflight_obj)
                    if preflight.count('-MD') != 1: raise RuntimeError('Missing native dependency flag')
                    preflight[preflight.index('-MD')] = '-M'
                    subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
                    deps = compiled_dependencies(preflight_obj)
                    old_deps = set(u['dependency_paths'])
                    if old_deps - deps: raise RuntimeError('Observer unexpectedly removed dependencies')
                    added = deps - old_deps
                    sdk = Path(command[0]).resolve().parents[2]
                    for p in added:
                        h = digest(Path(p))
                        if p in expected:
                            if expected[p] != h: raise RuntimeError('Changed shared dependency: ' + p)
                        elif not Path(p).is_relative_to(sdk):
                            raise RuntimeError('Unexpected new dependency outside the pinned SDK: ' + p)
                        expected[p] = h
                        watched[p] = h
                    verify({p: expected[p] for p in deps})
                    print('WP1340_NATIVE_COMPILE_BEGIN target=' + u['target'], flush=True)
                    subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
                    if compiled_dependencies(obj) != deps: raise RuntimeError('Actual dependency closure changed')
                    verify({p: expected[p] for p in deps})
                    u.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                        dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
                    watched[str(obj)] = u['candidate_sha256']
                    watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
                    report['compiled_targets'].append(u['target'])
                    report['added_dependencies'][u['target']] = sorted(added)
            finally:
                for p, data in originals.items(): Path(p).write_bytes(data)
        if not transaction.restored: raise RuntimeError('Engine source not restored')
        report['all_consumers_compiled'] = True
        command = list(baseline['link_command'])
        for u in selected:
            if u['archive'] is None:
                replace_link_input(command, Path(previous_units[u['target']]['candidate_object']),
                                   Path(u['candidate_object']))
        changed_archives = {u['archive'] for u in selected if u['archive'] is not None}
        for old in baseline['archives']:
            original = Path(old['original'])
            replacements = [v for v in units if v['archive'] == str(original)]
            members = archive_members(original)
            changed = {Path(v['candidate_object']).name: v for v in replacements}
            if len(changed) != len(replacements): raise RuntimeError('Duplicate archive member')
            for name, v in changed.items():
                if [h for n, h in members if n == name] != [v['original_sha256']]:
                    raise RuntimeError('Original archive member changed')
            archive = output / Path(old['path']).name
            shutil.copyfile(original, archive)
            scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [v['candidate_object'] for v in replacements], check=True)
            if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]:
                raise RuntimeError('Unintended archive member change')
            h = digest(archive)
            untouched = str(original) not in changed_archives
            if untouched and h != old['sha256']: raise RuntimeError('Unchanged archive did not reproduce WP1339')
            watched[str(archive)] = h
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=h,
                ordered_member_payloads_verified=True, replaced_members=sorted(changed),
                unchanged_archive_reproduced_exactly=untouched))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1340-v1-raw.elf'
        if command.count('-o') != 1: raise RuntimeError('Unexpected link output')
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        print('WP1340_NATIVE_LINK_BEGIN rebuilt=4 retained=28', flush=True)
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        report.update(raw_sha256=digest(raw), raw_bytes=raw.stat().st_size, link_passed=True)
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(BASELINE.parent / name, output / name)
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        report['source_restored'] = all(digest(Path(p)) == h for p, h in baseline['protected_original_sha256'].items())
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged'] or not report['source_restored']: raise RuntimeError('Authoritative input changed')
    for archive in scratch:
        if archive.parent != output: raise RuntimeError('Scratch archive escaped output')
        archive.unlink()
    print('WP1340_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

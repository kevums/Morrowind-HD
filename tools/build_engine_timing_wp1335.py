#!/usr/bin/env python3
"""Build the bounded engine/main-loop timing overlay on the verified WP1334 game."""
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

BASELINE = ROOT / 'artifacts/diagnostics/wp1334-texture-slots-nativepack-v1/candidate-identity.json'
BASELINE_SHA = 'e96d01a2dc3f9508785f22e7a965b6da0a57c851501f7083be40b8d12d5740bc'
CHANGED = 'platform/ps3/renderer/EngineFrameTiming.hpp'
PATCH = ROOT / 'overlays/openmw-0.51.0/wp1335-ps3-engine-frame-timing.patch'
ENGINE_NAME = 'apps/openmw/engine.cpp'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1334 baseline identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    if len(baseline['units']) != 32 or not all(baseline[k] for k in
            ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored')):
        raise RuntimeError('Expected complete WP1334 native baseline')
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    if set(manifest['source_sha256']) != {CHANGED}: raise RuntimeError('Unexpected native change scope')
    changed_path = str((ROOT / CHANGED).resolve())
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    if changed_path in expected: raise RuntimeError('Expected a new timing header')
    expected[changed_path] = manifest['source_sha256'][CHANGED]
    source_path = Path(baseline['source_identity'])
    if digest(source_path) != baseline['source_identity_sha256']: raise RuntimeError('Production source identity changed')
    source = json.loads(source_path.read_bytes())
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name, row in source['files'].items()}
    applied.update(baseline['engine_applied_copies'])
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
        str(BASELINE.parent / 'openmw-wp1334-v1-raw.elf'): baseline['raw_sha256'],
        str(manifest_path): digest(manifest_path), str(Path(__file__).resolve()): digest(Path(__file__).resolve())})
    units = copy.deepcopy(baseline['units'])
    selected = [u for u in units if u['target'].endswith('/engine.cpp.obj')]
    if len(selected) != 1: raise RuntimeError('Expected one engine consumer')
    for u in units:
        obj = Path(u['candidate_object'])
        watched[str(obj)] = u['candidate_sha256']
        watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(obj) != set(u['dependency_paths']) \
                or isolated_compile(rule(Path(u['build']), u['target']), obj) != u['compile_command']:
            raise RuntimeError('Retained native rule or dependencies changed')
    watched[str(PATCH)] = digest(PATCH)
    verify(watched)
    output.mkdir(parents=True)
    engine = Path(source['source_root']) / ENGINE_NAME
    candidate_source = output / 'engine-applied' / ENGINE_NAME
    candidate_source.parent.mkdir(parents=True)
    shutil.copyfile(applied[str(engine)]['path'], candidate_source)
    tree = output / 'engine-applied'
    subprocess.run(['git', '-C', str(tree), 'init', '-q'], check=True)
    apply = ['git', '-C', str(tree), '-c', 'core.autocrlf=false', 'apply']
    subprocess.run(apply + ['--check', str(PATCH)], check=True)
    subprocess.run(apply + [str(PATCH)], check=True)
    expected[str(engine)] = digest(candidate_source)
    engine_applied = copy.deepcopy(baseline['engine_applied_copies'])
    engine_applied[str(engine)] = dict(path=str(candidate_source), sha256=digest(candidate_source))
    watched[str(candidate_source)] = digest(candidate_source)
    report = dict(work_package='WP-1335', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        source_identity=str(source_path), source_identity_sha256=digest(source_path),
        engine_applied_copies=engine_applied, patch=str(PATCH), patch_sha256=digest(PATCH), expected_source_and_dependency_sha256=expected,
        protected_original_sha256=baseline['protected_original_sha256'],
        units=units, archives=[], compiled_targets=[], reused_baseline_units=31,
        all_consumers_compiled=False, link_passed=False, inputs_unchanged=False, source_restored=False,
        engine_source_overlays_applied=True, hardware_package_promoted=False)
    scratch = []
    try:
        u = selected[0]
        obj = output / Path(u['candidate_object']).name
        build = Path(u['build'])
        command = isolated_compile(rule(build, u['target']), obj)
        transaction = EngineSourceTransaction(source_path)
        with transaction:
            originals = {p: Path(p).read_bytes() for p in engine_applied}
            try:
                for p, row in engine_applied.items(): shutil.copyfile(row['path'], p)
                preflight_obj = output / 'dependency-only.o'
                preflight = isolated_compile(rule(build, u['target']), preflight_obj)
                if preflight.count('-MD') != 1: raise RuntimeError('Missing native dependency flag')
                preflight[preflight.index('-MD')] = '-M'
                subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
                deps = compiled_dependencies(preflight_obj)
                added = deps - set(u['dependency_paths'])
                allowed = {changed_path, str(ROOT / 'platform/ps3/renderer/NearbyRenderDiagnostic.hpp')}
                if set(u['dependency_paths']) - deps or not added.issubset(allowed) or changed_path not in added:
                    raise RuntimeError('Unexpected timing consumer dependencies: ' + repr(added))
                for p in added:
                    h = digest(Path(p))
                    if p in expected and expected[p] != h: raise RuntimeError('Changed shared dependency')
                    expected[p] = h
                    watched[p] = h
                verify({p: expected[p] for p in deps})
                print('WP1335_NATIVE_COMPILE_BEGIN engine=1 retained=31', flush=True)
                subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
                if compiled_dependencies(obj) != deps: raise RuntimeError('Actual dependency closure changed')
                verify({p: expected[p] for p in deps})
                u.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                    dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
                report['added_engine_dependencies'] = sorted(added)
                watched[str(obj)] = u['candidate_sha256']
                watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
            finally:
                for p, data in originals.items(): Path(p).write_bytes(data)
        if not transaction.restored: raise RuntimeError('Engine source not restored')
        report['compiled_targets'] = [u['target']]
        report['all_consumers_compiled'] = True
        command = list(baseline['link_command'])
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
            untouched = str(original) != u['archive']
            if untouched and h != old['sha256']: raise RuntimeError('Unchanged archive did not reproduce WP1334')
            watched[str(archive)] = h
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=h,
                ordered_member_payloads_verified=True, replaced_members=sorted(changed),
                unchanged_archive_reproduced_exactly=untouched))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1335-v1-raw.elf'
        if command.count('-o') != 1: raise RuntimeError('Unexpected link output')
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        print('WP1335_NATIVE_LINK_BEGIN rebuilt=1 retained=31', flush=True)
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
    print('WP1335_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

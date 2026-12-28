#!/usr/bin/env python3
"""Control the original global-map object, then build a one-object RGBA copy candidate."""
import argparse
import copy
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from build_large_alloc_trace_wp1341 import BASELINE, BASELINE_SHA
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import baseline_and_link
from prepare_rgba_copy_wp1342 import SOURCE, NAME, TARGET, SOURCE_SHA, OBJECT_SHA, HEADER
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--baseline-audit', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1339 identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    if len(baseline['units']) != 32: raise RuntimeError('Expected 32 controlled WP1339 objects')
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    if manifest['work_package'] != 'WP-1342' or manifest['source_sha256'] != {HEADER: digest(ROOT / HEADER)}:
        raise RuntimeError('Unexpected source scope')
    if manifest['engine_before_sha256'] != SOURCE_SHA or manifest['original_object_sha256'] != OBJECT_SHA:
        raise RuntimeError('Global map control identity changed')
    audit_path = args.baseline_audit.resolve(strict=True)
    audit = json.loads(audit_path.read_bytes())
    if audit['work_package'] != 'WP-1339' or not audit['verification_passed'] or audit['native_evidence'] != str(BASELINE):
        raise RuntimeError('Expected a verified WP1339 baseline')
    source_path = Path(baseline['source_identity'])
    if digest(source_path) != baseline['source_identity_sha256']: raise RuntimeError('Engine source identity changed')
    source = json.loads(source_path.read_bytes())
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    applied = {str(SOURCE / n): dict(path=r['production'], sha256=r['production_sha256']) for n, r in source['files'].items()}
    engine_applied = copy.deepcopy(baseline['engine_applied_copies'])
    candidate_source = Path(manifest['candidate_snapshot_root']) / NAME
    engine_applied[str(SOURCE / NAME)] = dict(path=str(candidate_source), sha256=manifest['engine_candidate_sha256'])
    applied.update(engine_applied)
    _, link, watched = baseline_and_link()
    watched.update(audit['checked_files_sha256'])
    watched.update(source['input_sha256'])
    watched.update(manifest['host_files_sha256'])
    watched.update({str(BASELINE): BASELINE_SHA, str(manifest_path): digest(manifest_path),
        str(audit_path): digest(audit_path), str(source_path): baseline['source_identity_sha256'],
        str(candidate_source): manifest['engine_candidate_sha256'],
        str(Path(manifest['before_snapshot_root']) / NAME): SOURCE_SHA,
        str(ROOT / HEADER): manifest['source_sha256'][HEADER],
        str(Path(manifest['candidate_snapshot_root']) / HEADER): manifest['source_sha256'][HEADER],
        manifest['patch']: manifest['patch_sha256']})
    for p in (Path(__file__).resolve(), ROOT / 'tools/prepare_rgba_copy_wp1342.py',
              ROOT / 'tests/renderer/test_rgba_image_copy_wp1342.cpp', ROOT / 'scripts/check-rgba-image-copy-wp1342.sh'):
        watched[str(p)] = digest(p)
    protected = dict(baseline['protected_original_sha256'])
    protected.update({str(SOURCE / NAME): SOURCE_SHA, str(ENGINE / TARGET): OBJECT_SHA})
    if len(protected) != 42: raise RuntimeError('Unexpected extended protection set')
    watched.update(protected)
    for a in link['archives']:
        if not a['ordered_member_payloads_match_expected']: raise RuntimeError('Unverified OSG archive')
        watched[a['path']] = a['sha256']
    units = copy.deepcopy(baseline['units'])
    for u in units:
        obj = Path(u['candidate_object'])
        watched[u['original_object']] = u['original_sha256']
        if compiled_dependencies(obj) != set(u['dependency_paths']) \
                or isolated_compile(rule(Path(u['build']), u['target']), obj) != u['compile_command']:
            raise RuntimeError('Retained native object rule or dependencies changed')
    if any(u['target'] == TARGET for u in units): raise RuntimeError('Expected a newly controlled global-map consumer')
    verify(watched)
    output.mkdir(parents=True)
    report = dict(work_package='WP-1342', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        source_identity=str(source_path), source_identity_sha256=digest(source_path),
        engine_applied_copies=engine_applied, expected_source_and_dependency_sha256=expected,
        protected_original_sha256=protected, units=units, archives=[], compiled_targets=[], reused_baseline_units=32,
        original_global_map_reproduced=False, all_consumers_compiled=False, link_passed=False,
        inputs_unchanged=False, source_restored=False, engine_source_overlays_applied=True,
        hardware_package_promoted=False, allocation_wrappers_linked=False)
    scratch = []
    try:
        original_rule = rule(ENGINE, TARGET)
        control = output / 'globalmap-control.cpp.obj'
        command = isolated_compile(original_rule, control)
        preflight_obj = output / 'control-dependency.o'
        preflight = isolated_compile(command, preflight_obj)
        preflight[preflight.index('-MD')] = '-M'
        subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
        control_deps = compiled_dependencies(preflight_obj)
        control_hashes = {p: digest(Path(p)) for p in control_deps}
        for p, h in control_hashes.items():
            if p in watched and watched[p] != h: raise RuntimeError('Unexpected original control dependency: ' + p)
            watched[p] = h
        print('WP1342_GLOBAL_MAP_CONTROL_COMPILE_BEGIN', flush=True)
        subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
        if compiled_dependencies(control) != control_deps or digest(control) != OBJECT_SHA:
            raise RuntimeError('Unchanged global-map object did not reproduce exactly')
        report.update(original_global_map_reproduced=True, control_object=str(control),
            control_object_sha256=digest(control), control_compile_command=command,
            control_dependency_sha256=control_hashes, control_dependencies_sha256=digest(Path(str(control) + '.d')))
        verify(watched)
        print('WP1342_GLOBAL_MAP_CONTROL_PASS', flush=True)
        transaction = EngineSourceTransaction(source_path)
        with transaction:
            originals = {p: Path(p).read_bytes() for p in engine_applied}
            try:
                for p, row in engine_applied.items(): shutil.copyfile(row['path'], p)
                obj = output / 'globalmap.cpp.obj'
                command = isolated_compile(original_rule, obj)
                preflight_obj = output / 'candidate-dependency.o'
                preflight = isolated_compile(command, preflight_obj)
                preflight[preflight.index('-MD')] = '-M'
                subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
                deps = compiled_dependencies(preflight_obj)
                if control_deps - deps: raise RuntimeError('Unexpected removed map dependency')
                for p in deps:
                    h = digest(Path(p))
                    if p in applied:
                        if h != applied[p]['sha256']: raise RuntimeError('Applied dependency mismatch: ' + p)
                        watched[applied[p]['path']] = h
                    elif p in expected and expected[p] != h:
                        raise RuntimeError('Baseline production dependency changed: ' + p)
                    elif p in control_hashes and control_hashes[p] != h:
                        raise RuntimeError('Unreviewed dependency change: ' + p)
                    else:
                        watched[p] = h
                    expected[p] = h
                print('WP1342_GLOBAL_MAP_CANDIDATE_COMPILE_BEGIN', flush=True)
                subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                if compiled_dependencies(obj) != deps: raise RuntimeError('Candidate dependency closure changed')
                verify({p: expected[p] for p in deps})
                units.append(dict(build=str(ENGINE), target=TARGET, archive=str(ENGINE / 'apps/openmw/libopenmw-lib.a'),
                    original_object=str(ENGINE / TARGET), original_sha256=OBJECT_SHA,
                    candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                    dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d'))))
                report['compiled_targets'] = [TARGET]
                report['added_dependencies'] = {TARGET: sorted(deps - control_deps)}
            finally:
                for p, data in originals.items(): Path(p).write_bytes(data)
        if not transaction.restored: raise RuntimeError('Engine source was not restored')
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
            untouched = str(original) != str(ENGINE / 'apps/openmw/libopenmw-lib.a')
            if untouched and h != old['sha256']: raise RuntimeError('Unchanged archive did not reproduce WP1339')
            watched[str(archive)] = h
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=h,
                ordered_member_payloads_verified=True, replaced_members=sorted(changed),
                unchanged_archive_reproduced_exactly=untouched))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1342-v1-raw.elf'
        if command.count('-o') != 1 or any('--wrap' in x for x in command): raise RuntimeError('Unexpected link shape')
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        print('WP1342_NATIVE_LINK_BEGIN rebuilt=1 retained=32', flush=True)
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
        report['source_restored'] = all(digest(Path(p)) == h for p, h in protected.items())
        report['watched_input_sha256'] = {p: h for p, h in watched.items() if Path(p) not in scratch}
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged'] or not report['source_restored']: raise RuntimeError('Authoritative input changed')
    for archive in scratch:
        if archive.parent != output: raise RuntimeError('Scratch archive escaped output')
        archive.unlink()
    print('WP1342_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

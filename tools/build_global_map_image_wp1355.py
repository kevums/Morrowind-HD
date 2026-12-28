#!/usr/bin/env python3
"""Build a global-overlay image candidate while retaining the WP1350 game baseline."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import baseline_and_link
from prepare_global_map_image_wp1355 import BASELINE, BASELINE_SHA, SOURCE, TARGETS, SOURCE_SHA, OBJECT_SHA, HEADERS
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
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1350 baseline changed')
    baseline = json.loads(BASELINE.read_bytes())
    assert len(baseline['units']) == 34 and len(baseline['protected_original_sha256']) == 45
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest['work_package'] == 'WP-1355' and manifest['baseline_sha256'] == BASELINE_SHA
    assert manifest['source_sha256'] == {name: digest(ROOT / name) for name in HEADERS}
    assert manifest['targets'] == TARGETS
    assert len(TARGETS) == 1 and all(t in {u['target'] for u in baseline['units']} for t in TARGETS.values())
    audit_path = args.baseline_audit.resolve(strict=True)
    assert str(audit_path) == manifest['baseline_audit'] and digest(audit_path) == manifest['baseline_audit_sha256']
    audit = json.loads(audit_path.read_bytes())
    assert audit['work_package'] == 'WP-1350' and audit['verification_passed'] and audit['native_evidence'] == str(BASELINE)
    source_path = Path(baseline['source_identity'])
    if digest(source_path) != baseline['source_identity_sha256']: raise RuntimeError('Production source changed')
    source = json.loads(source_path.read_bytes())
    applied = {str(SOURCE / name): dict(path=row['production'], sha256=row['production_sha256']) for name, row in source['files'].items()}
    baseline_applied = copy.deepcopy(baseline['engine_applied_copies'])
    applied.update(baseline_applied)
    candidate_applied = copy.deepcopy(baseline_applied)
    for name, h in manifest['engine_candidate_sha256'].items():
        candidate_applied[str(SOURCE / name)] = dict(path=str(Path(manifest['candidate_snapshot_root']) / name), sha256=h)
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    _, link, watched = baseline_and_link()
    watched.update(audit['checked_files_sha256'])
    watched.update(manifest['host_files_sha256'])
    watched[manifest['host_manifest']] = manifest['host_manifest_sha256']
    watched.update(source['input_sha256'])
    for name in manifest['targets']:
        watched[str(Path(manifest['before_snapshot_root']) / name)] = manifest['engine_before_sha256'][name]
        watched[str(Path(manifest['candidate_snapshot_root']) / name)] = manifest['engine_candidate_sha256'][name]
    protected = dict(baseline['protected_original_sha256'])
    protected.update({str(SOURCE / name): h for name, h in SOURCE_SHA.items()})
    protected.update({str(ENGINE / target): h for target, h in OBJECT_SHA.items()})
    assert len(protected) == 45 and protected == baseline['protected_original_sha256']
    watched.update(protected)
    watched.update({str(BASELINE): BASELINE_SHA, str(manifest_path): digest(manifest_path), str(audit_path): digest(audit_path),
        manifest['patch']: manifest['patch_sha256']})
    for name in HEADERS:
        watched[str(ROOT / name)] = manifest['source_sha256'][name]
        watched[str(Path(manifest['candidate_snapshot_root']) / name)] = manifest['source_sha256'][name]
    for name in ('tools/build_global_map_image_wp1355.py', 'tools/prepare_global_map_image_wp1355.py',
                 'scripts/check-global-map-image-wp1355.sh', 'tests/renderer/test_global_map_image_wp1355.cpp'):
        watched[str(ROOT / name)] = digest(ROOT / name)
    units = copy.deepcopy(baseline['units'])
    old_units = {u['target']: copy.deepcopy(u) for u in units}
    for u in units:
        assert compiled_dependencies(Path(u['candidate_object'])) == set(u['dependency_paths'])
        assert isolated_compile(rule(Path(u['build']), u['target']), Path(u['candidate_object'])) == u['compile_command']
    verify(watched)
    output.mkdir(parents=True)
    report = dict(work_package='WP-1355', diagnostic_only=False, production_candidate=True, production_baseline_promoted=False, baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path), source_identity=str(source_path),
        source_identity_sha256=digest(source_path), engine_applied_copies=candidate_applied,
        expected_source_and_dependency_sha256=expected, protected_original_sha256=protected, units=units, archives=[],
        controls=[], compiled_targets=[], reused_baseline_units=33, original_consumers_reproduced=False,
        all_consumers_compiled=False, link_passed=False, inputs_unchanged=False, source_restored=False,
        engine_source_overlays_applied=True, hardware_package_promoted=False, allocation_wrappers_linked=False)
    scratch = []
    try:
        with EngineSourceTransaction(source_path) as transaction:
            saved = {p: Path(p).read_bytes() for p in candidate_applied}
            try:
                for p, row in baseline_applied.items(): shutil.copyfile(row['path'], p)
                for name, target in manifest['targets'].items():
                    obj = output / 'controls' / Path(target).name
                    obj.parent.mkdir(exist_ok=True)
                    command = isolated_compile(rule(ENGINE, target), obj)
                    print('WP1355_CONTROL_COMPILE_BEGIN target=' + target, flush=True)
                    subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                    expected_obj = old_units[target]['candidate_sha256'] if target in old_units else OBJECT_SHA[target]
                    if digest(obj) != expected_obj: raise RuntimeError('Production consumer did not reproduce: ' + name)
                    deps = compiled_dependencies(obj)
                    for p in deps:
                        h = digest(Path(p))
                        if p in applied:
                            if applied[p]['sha256'] != h: raise RuntimeError('Applied control dependency changed: ' + p)
                            watched[applied[p]['path']] = h
                        else:
                            if p in expected and expected[p] != h: raise RuntimeError('Control dependency changed: ' + p)
                            watched[p] = h
                        expected[p] = h
                    report['controls'].append(dict(target=target, object=str(obj), sha256=expected_obj,
                        command=command, dependency_paths=sorted(deps), dependency_file_sha256=digest(Path(str(obj) + '.d'))))
                report['original_consumers_reproduced'] = True
                print('WP1355_CONTROLS_PASS count=1', flush=True)
                for p, row in candidate_applied.items(): shutil.copyfile(row['path'], p)
                candidate_paths = dict(applied); candidate_paths.update(candidate_applied)
                for name, target in manifest['targets'].items():
                    obj = output / 'objects' / Path(target).name
                    obj.parent.mkdir(exist_ok=True)
                    command = isolated_compile(rule(ENGINE, target), obj)
                    preflight_obj = obj.with_suffix('.preflight')
                    preflight = isolated_compile(command, preflight_obj)
                    preflight[preflight.index('-MD')] = '-M'
                    subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
                    deps = compiled_dependencies(preflight_obj)
                    control = next(c for c in report['controls'] if c['target'] == target)
                    if set(control['dependency_paths']) - deps: raise RuntimeError('Unexpected removed dependency')
                    for p in deps:
                        h = digest(Path(p))
                        if p in candidate_paths:
                            if candidate_paths[p]['sha256'] != h: raise RuntimeError('Applied candidate dependency changed: ' + p)
                            watched[candidate_paths[p]['path']] = h
                        else:
                            if p in expected and expected[p] != h: raise RuntimeError('Unexpected candidate dependency: ' + p)
                            watched[p] = h
                        expected[p] = h
                    print('WP1355_CANDIDATE_COMPILE_BEGIN target=' + target, flush=True)
                    subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                    assert compiled_dependencies(obj) == deps
                    verify({p: expected[p] for p in deps})
                    original_sha = OBJECT_SHA[target]
                    archive = ENGINE / ('apps/openmw/libopenmw-lib.a' if name.startswith('apps/') else 'components/libcomponents.a')
                    u = dict(build=str(ENGINE), target=target, archive=str(archive), original_object=str(ENGINE / target),
                        original_sha256=original_sha, candidate_object=str(obj), candidate_sha256=digest(obj),
                        compile_command=command, dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
                    if target in old_units: units[units.index(next(x for x in units if x['target'] == target))] = u
                    else: units.append(u)
                    report['compiled_targets'].append(target)
            finally:
                for p, data in saved.items(): Path(p).write_bytes(data)
        assert transaction.restored and len(units) == 34
        report['all_consumers_compiled'] = True
        command = list(baseline['link_command'])
        for old in baseline['archives']:
            original = Path(old['original'])
            replacements = [u for u in units if u['archive'] == str(original)]
            members = archive_members(original)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            assert len(changed) == len(replacements)
            for name, u in changed.items():
                if [h for n, h in members if n == name] != [u['original_sha256']]: raise RuntimeError('Original archive member changed')
            archive = output / Path(old['path']).name
            shutil.copyfile(original, archive); scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]:
                raise RuntimeError('Unintended archive member change')
            unchanged = original != ENGINE / 'apps/openmw/libopenmw-lib.a'
            if unchanged and digest(archive) != old['sha256']: raise RuntimeError('Unchanged baseline archive drifted')
            watched[str(archive)] = digest(archive)
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=digest(archive),
                ordered_member_payloads_verified=True, replaced_members=sorted(changed), unchanged_archive_reproduced_exactly=unchanged))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1355-v1-raw.elf'
        assert command.count('-o') == 1 and not any('--wrap' in x for x in command)
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        env = sdk_environment(command); env.update(link['sdk_environment'])
        print('WP1355_NATIVE_LINK_BEGIN rebuilt=1 retained=33', flush=True)
        subprocess.run(command, cwd=ENGINE, env=env, check=True)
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
    if not report['inputs_unchanged'] or not report['source_restored']: raise RuntimeError('Authoritative inputs changed')
    for archive in scratch:
        assert archive.parent == output
        archive.unlink()
    print('WP1355_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

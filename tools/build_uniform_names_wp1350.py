#!/usr/bin/env python3
"""Reproduce WP1349's renderer, then build prepared names with all other units retained."""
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
from prepare_uniform_names_wp1350 import BASELINE, BASELINE_SHA, NAME, BEFORE_SHA, transform
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

TARGET = 'components/CMakeFiles/components.dir/home/kevums/.cache/openmw-ps3/repo-link/' + NAME + '.obj'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--host-manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    assert digest(BASELINE) == BASELINE_SHA
    baseline = json.loads(BASELINE.read_bytes())
    assert len(baseline['units']) == 34 and len(baseline['protected_original_sha256']) == 45
    assert all(baseline[k] for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged', 'source_restored'))
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest['work_package'] == 'WP-1350' and manifest['baseline_sha256'] == BASELINE_SHA
    assert manifest['source_sha256'] == {NAME: digest(ROOT / NAME)}
    assert manifest['before_source_sha256'] == {NAME: BEFORE_SHA}
    before_path = Path(manifest['before_snapshot_root']) / NAME
    candidate_path = Path(manifest['candidate_snapshot_root']) / NAME
    assert digest(before_path) == BEFORE_SHA
    assert candidate_path.read_text() == transform(before_path.read_text()) == (ROOT / NAME).read_text()
    audit_path = Path(manifest['baseline_audit'])
    assert digest(audit_path) == manifest['baseline_audit_sha256']
    audit = json.loads(audit_path.read_bytes())
    assert audit['work_package'] == 'WP-1349' and audit['verification_passed'] and audit['native_evidence'] == str(BASELINE)
    host_path = args.host_manifest.resolve(strict=True)
    host = json.loads(host_path.read_bytes())
    assert host['work_package'] == 'WP-1350' and host['host_regressions_passed']
    source_path = Path(baseline['source_identity'])
    assert digest(source_path) == baseline['source_identity_sha256']
    source = json.loads(source_path.read_bytes())
    applied = {str(Path(source['source_root']) / name): dict(path=row['production'], sha256=row['production_sha256'])
        for name, row in source['files'].items()}
    applied.update(baseline['engine_applied_copies'])
    assert len(baseline['engine_applied_copies']) == 7
    live = str((ROOT / NAME).resolve())
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    assert expected[live] == BEFORE_SHA
    expected[live] = manifest['source_sha256'][NAME]
    _, link, watched = baseline_and_link()
    watched.update(audit['checked_files_sha256'])
    assert watched[live] == BEFORE_SHA
    # The fresh baseline audit verified the old live source before preparation.
    # Keep that exact source as a snapshot and watch the candidate at the live path.
    watched[live] = expected[live]
    watched[str(before_path)] = BEFORE_SHA
    watched[str(candidate_path)] = expected[live]
    watched.update(host['checked_files_sha256'])
    watched.update(source['input_sha256'])
    for p, h in expected.items():
        if p in applied:
            assert applied[p]['sha256'] == h
            watched[applied[p]['path']] = h
        else: watched[p] = h
    protected = dict(baseline['protected_original_sha256'])
    assert live not in protected
    watched.update(protected)
    watched.update({str(BASELINE): BASELINE_SHA, str(manifest_path): digest(manifest_path),
        str(host_path): digest(host_path), str(audit_path): digest(audit_path),
        manifest['patch']: manifest['patch_sha256'], str(Path(__file__).resolve()): digest(Path(__file__).resolve())})
    units = copy.deepcopy(baseline['units'])
    old_units = {u['target']: copy.deepcopy(u) for u in units}
    selected = [u for u in units if live in u['dependency_paths']]
    assert len(selected) == 1 and selected[0]['target'] == TARGET
    for u in units:
        obj = Path(u['candidate_object'])
        assert compiled_dependencies(obj) == set(u['dependency_paths'])
        assert isolated_compile(rule(Path(u['build']), u['target']), obj) == u['compile_command']
    verify(watched)
    output.mkdir(parents=True)
    report = dict(work_package='WP-1350', diagnostic_only=False, production_candidate=True, production_baseline_promoted=False,
        baseline=str(BASELINE), baseline_sha256=BASELINE_SHA, source_manifest=str(manifest_path),
        source_manifest_sha256=digest(manifest_path), host_manifest=str(host_path), host_manifest_sha256=digest(host_path),
        source_identity=str(source_path), source_identity_sha256=digest(source_path),
        engine_applied_copies=baseline['engine_applied_copies'], expected_source_and_dependency_sha256=expected,
        protected_original_sha256=protected, units=units, archives=[], controls=[], compiled_targets=[], reused_baseline_units=33,
        original_consumers_reproduced=False, all_consumers_compiled=False, link_passed=False, inputs_unchanged=False,
        source_restored=False, engine_source_overlays_applied=True, hardware_package_promoted=False, allocation_wrappers_linked=False)
    scratch = []
    try:
        with EngineSourceTransaction(source_path) as transaction:
            saved = {p: Path(p).read_bytes() for p in baseline['engine_applied_copies']}
            candidate_bytes = (ROOT / NAME).read_bytes()
            try:
                for p, row in baseline['engine_applied_copies'].items(): shutil.copyfile(row['path'], p)
                shutil.copyfile(before_path, live)
                obj = output / 'controls' / Path(TARGET).name
                obj.parent.mkdir()
                command = isolated_compile(rule(ENGINE, TARGET), obj)
                print('WP1350_CONTROL_COMPILE_BEGIN target=' + TARGET, flush=True)
                subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                assert digest(obj) == old_units[TARGET]['candidate_sha256'], 'WP1349 renderer control did not reproduce'
                deps = compiled_dependencies(obj)
                assert deps == set(old_units[TARGET]['dependency_paths'])
                control_expected = dict(expected); control_expected[live] = BEFORE_SHA
                verify({p: control_expected[p] for p in deps})
                report['controls'].append(dict(target=TARGET, object=str(obj), sha256=digest(obj), command=command,
                    dependency_paths=sorted(deps), dependency_file_sha256=digest(Path(str(obj) + '.d'))))
                report['original_consumers_reproduced'] = True
                print('WP1350_CONTROLS_PASS count=1', flush=True)
                Path(live).write_bytes(candidate_bytes)
                obj = output / 'objects' / Path(TARGET).name
                obj.parent.mkdir()
                command = isolated_compile(rule(ENGINE, TARGET), obj)
                preflight_obj = obj.with_suffix('.preflight')
                preflight = isolated_compile(command, preflight_obj)
                preflight[preflight.index('-MD')] = '-M'
                subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
                candidate_deps = compiled_dependencies(preflight_obj)
                assert not deps - candidate_deps, 'Unexpected removed dependency'
                sdk = Path(command[0]).resolve().parents[2]
                for p in candidate_deps - deps:
                    assert p in expected or Path(p).is_relative_to(sdk), 'Unexpected non-SDK added dependency'
                    h = digest(Path(p))
                    assert p not in expected or expected[p] == h
                    expected[p] = h; watched[p] = h
                verify({p: expected[p] for p in candidate_deps})
                print('WP1350_CANDIDATE_COMPILE_BEGIN target=' + TARGET, flush=True)
                subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                assert compiled_dependencies(obj) == candidate_deps
                verify({p: expected[p] for p in candidate_deps})
                selected[0].update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                    dependency_paths=sorted(candidate_deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
                report['compiled_targets'].append(TARGET)
                report['added_dependencies'] = sorted(candidate_deps - deps)
            finally:
                Path(live).write_bytes(candidate_bytes)
                for p, data in saved.items(): Path(p).write_bytes(data)
        assert transaction.restored
        report['all_consumers_compiled'] = True
        command = list(baseline['link_command'])
        for old in baseline['archives']:
            original = Path(old['original'])
            replacements = [u for u in units if u['archive'] == str(original)]
            members = archive_members(original)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            assert len(changed) == len(replacements)
            for name, u in changed.items():
                assert [h for n, h in members if n == name] == [u['original_sha256']]
            archive = output / Path(old['path']).name
            shutil.copyfile(original, archive); scratch.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            assert archive_members(archive) == [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]
            unchanged = str(original) != selected[0]['archive']
            if unchanged: assert digest(archive) == old['sha256'], 'Retained archive drifted'
            watched[str(archive)] = digest(archive)
            report['archives'].append(dict(original=str(original), path=str(archive), sha256=digest(archive),
                ordered_member_payloads_verified=True, replaced_members=sorted(changed), unchanged_archive_reproduced_exactly=unchanged))
            replace_link_input(command, Path(old['path']), archive)
        raw = output / 'openmw-wp1350-v1-raw.elf'
        assert command.count('-o') == 1 and not any('--wrap' in x for x in command)
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        env = sdk_environment(command); env.update(link['sdk_environment'])
        print('WP1350_NATIVE_LINK_BEGIN rebuilt=1 retained=33', flush=True)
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
    assert report['inputs_unchanged'] and report['source_restored'], 'Authoritative inputs changed'
    for archive in scratch:
        assert archive.parent == output
        archive.unlink()
    print('WP1350_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__': main()

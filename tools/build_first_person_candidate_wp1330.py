#!/usr/bin/env python3
"""Link the first-person callbacks over the reproduced production engine source."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import replace_link_input, verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import BASELINE, BASELINE_SHA, CHANGED, ADDED, ENGINE_FILES, baseline_and_link, select_units
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine-control', type=Path, required=True)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--native-control', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    control_path = args.engine_control.resolve(strict=True)
    control = json.loads(control_path.read_bytes())
    if control.get('scope') != 'unchanged engine controls' or len(control['units']) != 15 \
            or not all(control.get(k) is True for k in ('passed', 'inputs_unchanged', 'source_restored')) \
            or not all(u.get('reproduced_exactly') is True for u in control['units']):
        raise RuntimeError('Expected all 15 exact original engine controls')
    source = EngineSourceTransaction(control['source_identity'])
    if digest(source.path) != control['source_identity_sha256']:
        raise RuntimeError('Reconstructed engine source identity changed')
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    declared = manifest['source_sha256']
    if set(declared) != CHANGED | ADDED:
        raise RuntimeError('Unexpected root source scope')
    declared = {str((ROOT / p).resolve()): h for p, h in declared.items()}
    baseline, link, watched = baseline_and_link()
    if not all(baseline.get(k) is True for k in ('all_consumers_compiled', 'link_passed', 'inputs_unchanged')):
        raise RuntimeError('Incomplete native baseline')
    units, selected, excluded = select_units(baseline)
    controls = {(u['build'], u['target']): u for u in control['units']}
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    # Rebuilding original engine consumers requires the retained production
    # headers. A baseline component using one of those headers also needs a
    # rebuild even if it does not include a changed first-person header.
    source_differences = {p for p, h in source.expected.items() if p in expected and expected[p] != h}
    selected.update((u['build'], u['target']) for u in units if source_differences.intersection(u['dependency_paths']))
    if len(units) != 31 or len(selected) != 28:
        raise RuntimeError('Review changed native consumer scope')
    for u in units:
        key = (u['build'], u['target'])
        watched[u['original_object']] = u['original_sha256']
        if key in controls:
            old = controls[key]
            if old['original_sha256'] != u['original_sha256']:
                raise RuntimeError('Engine object identity changed')
            obj = Path(old['control_object'])
            watched[str(obj)] = old['control_sha256']
            watched[str(obj) + '.d'] = old['dependency_file_sha256']
            if compiled_dependencies(obj) != set(old['dependency_paths']) \
                    or isolated_compile(rule(Path(u['build']), u['target']), obj) != old['compile_command']:
                raise RuntimeError('Original engine compiler command or dependencies changed')
        else:
            obj = Path(u['candidate_object'])
            watched[str(obj)] = u['candidate_sha256']
            watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
            if compiled_dependencies(obj) != set(u['dependency_paths']) \
                    or isolated_compile(rule(Path(u['build']), u['target']), obj) != u['compile_command']:
                raise RuntimeError('Retained baseline compiler command or dependencies changed')
    expected.update(control['expected_dependency_sha256'])
    expected.update(declared)
    expected.update(source.expected)
    patch = ROOT / 'overlays/openmw-0.51.0/wp1329-ps3-first-person-callbacks.patch'
    watched.update({str(p): digest(p) for p in (control_path, source.path, manifest_path, patch,
        Path(__file__).resolve(), ROOT / 'tools/engine_source_transaction_wp1330.py')})
    for a in link['archives']:
        if not a['ordered_member_payloads_match_expected']:
            raise RuntimeError('Unverified reconstructed OSG archive')
        watched[a['path']] = a['sha256']
    watched.update(expected)
    # Before the source transaction, check against the restored source instead.
    verify({**watched, **source.originals})
    output.mkdir(parents=True)
    report = dict(work_package='WP-1330', baseline=str(BASELINE), baseline_sha256=BASELINE_SHA,
        engine_control=str(control_path), engine_control_sha256=digest(control_path),
        source_identity=str(source.path), source_identity_sha256=digest(source.path),
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        expected_source_and_dependency_sha256=expected, compiled_targets=[],
        selected_consumers=sorted(':'.join(k) for k in selected), excluded_probe_targets=excluded,
        reused_baseline_units=3, units=units, archives=[], engine_applied_copies={},
        all_consumers_compiled=False, link_passed=False, inputs_unchanged=False,
        source_restored=False, hardware_package_promoted=False)
    scratch = []
    def save(): (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    try:
        with source:
            command = ['git', '-C', str(source.source), 'apply', '--recount']
            subprocess.run(command + ['--check', str(patch)], check=True)
            subprocess.run(command + [str(patch)], check=True)
            for relative in ENGINE_FILES:
                original = str(source.source / relative)
                h = digest(Path(original))
                if h == source.expected[original]: raise RuntimeError('First-person overlay did not apply')
                applied = output / 'engine-applied' / relative
                applied.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(original, applied)
                source.expected[original] = h
                expected[original] = watched[original] = h
                report['engine_applied_copies'][original] = dict(path=str(applied), sha256=h)
            verify(watched)
            for index, u in enumerate(units):
                if (u['build'], u['target']) not in selected: continue
                build = Path(u['build'])
                directory = output / 'objects' / str(index)
                directory.mkdir(parents=True)
                obj = directory / Path(u['original_object']).name
                command = isolated_compile(rule(build, u['target']), obj)
                watched[command[0]] = digest(Path(command[0]))
                preflight = isolated_compile(rule(build, u['target']), directory / 'dependency-only.o')
                if preflight.count('-MD') != 1: raise RuntimeError('Expected native dependency flag')
                preflight[preflight.index('-MD')] = '-M'
                print('WP1330_NATIVE_COMPILE_BEGIN index=' + str(index) + ' target=' + u['target'], flush=True)
                subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
                deps = compiled_dependencies(directory / 'dependency-only.o')
                if not deps <= set(expected):
                    raise RuntimeError('Unpinned compiler dependency: ' + str(deps - set(expected)))
                verify({p: expected[p] for p in deps})
                subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
                if compiled_dependencies(obj) != deps: raise RuntimeError('Actual dependency closure changed')
                u.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                    dependency_paths=sorted(deps), generated_dependencies_sha256=digest(Path(str(obj) + '.d')),
                    generated_dependency_closure_matched=True)
                watched[str(obj)] = u['candidate_sha256']
                watched[str(obj) + '.d'] = u['generated_dependencies_sha256']
                report['compiled_targets'].append(u['target'])
                save()
                print('WP1330_NATIVE_COMPILE_PASS index=' + str(index), flush=True)
            report['all_consumers_compiled'] = True
            verify(watched)
            command = list(link['control_link_command'])
            for original in sorted({u['archive'] for u in units if u['archive']}):
                archive_source = Path(original)
                replacements = [u for u in units if u['archive'] == original]
                members = archive_members(archive_source)
                changed = {Path(u['candidate_object']).name: u for u in replacements}
                if len(changed) != len(replacements): raise RuntimeError('Duplicate archive replacement member')
                for name, u in changed.items():
                    if [h for n, h in members if n == name] != [u['original_sha256']]:
                        raise RuntimeError('Original archive member changed: ' + name)
                archive = output / (('rsx-' if Path(replacements[0]['build']) == RSX else 'engine-') + archive_source.name)
                shutil.copyfile(archive_source, archive)
                scratch.append(archive)
                ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
                subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
                if archive_members(archive) != [(n, changed[n]['candidate_sha256'] if n in changed else h) for n, h in members]:
                    raise RuntimeError('Unintended archive member change')
                watched[str(archive)] = digest(archive)
                report['archives'].append(dict(original=original, path=str(archive), sha256=digest(archive),
                    ordered_member_payloads_verified=True, replaced_members=sorted(changed)))
                replace_link_input(command, archive_source, archive)
            for u in units:
                if not u['archive']:
                    replace_link_input(command, Path(u['original_object']), Path(u['candidate_object']))
            raw = output / 'openmw-wp1330-v1-raw.elf'
            if command.count('-o') != 1: raise RuntimeError('Unexpected raw output rule')
            command[command.index('-o') + 1] = str(raw)
            report['link_command'] = command
            environment = sdk_environment(command)
            environment.update(link['sdk_environment'])
            print('WP1330_NATIVE_LINK_BEGIN rebuilt=28 reused=3', flush=True)
            subprocess.run(command, cwd=ENGINE, env=environment, check=True)
            report.update(raw_sha256=digest(raw), raw_bytes=raw.stat().st_size, link_passed=True)
            for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
                shutil.copyfile(args.native_control / name, output / name)
            verify(watched)
            report['inputs_unchanged'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['source_restored'] = source.restored
        report['active_source_changed'] = source.changed
        report['changed_inputs'] = [p for p, h in watched.items() if p not in source.expected and digest(Path(p)) != h]
        report['inputs_unchanged'] = report['inputs_unchanged'] and not report['changed_inputs'] and not source.changed
        save()
    if not report['inputs_unchanged'] or not report['source_restored']:
        raise RuntimeError('Native inputs changed or originals did not restore')
    # Only this builder's verified scratch archive copies are removed.
    for archive in scratch:
        if archive.parent != output: raise RuntimeError('Scratch archive escaped output directory')
        archive.unlink()
    print('WP1330_NATIVE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

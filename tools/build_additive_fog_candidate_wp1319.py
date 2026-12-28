#!/usr/bin/env python3
"""Compile all verified linked consumers and relink an isolated additive fog candidate."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, HEADERS, select_units, isolated_compile, sdk_environment
from compile_native_world_unit_wp1317 import CENSUS, compiled_dependencies
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


CHANGED = set(HEADERS) | {CENSUS, 'platform/ps3/rsx/RsxNativeWorldBackend.cpp'}
ADDED = {'platform/ps3/renderer/WorldFragmentState.hpp'}


def verify(inputs):
    changed = [p for p, sha in inputs.items() if digest(Path(p)) != sha]
    if changed:
        raise RuntimeError('Input identities changed: ' + ', '.join(changed))


def replace_link_input(command, original, replacement):
    matches = []
    for index, token in enumerate(command):
        if token.startswith('-'):
            continue
        p = Path(token)
        if (p if p.is_absolute() else ENGINE / p).resolve() == original.resolve():
            matches.append(index)
    if len(matches) != 1:
        raise RuntimeError('Expected one exact link input: ' + str(original))
    command[matches[0]] = str(replacement)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', type=Path, required=True)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--native-control', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists():
        parser.error('Candidate output must be new')
    control = json.loads(args.control.read_text())
    manifest = json.loads(args.source_manifest.read_text())
    declared = manifest['source_sha256']
    if set(declared) != CHANGED | ADDED:
        raise RuntimeError('Unexpected changed/new source scope')
    if control.get('all_controls_reproduced_exactly') is not True or control.get('inputs_unchanged') is not True \
            or len(control['units']) != 16 or not all(u['control_reproduced_exactly'] for u in control['units']):
        raise RuntimeError('Expected exact controls for every linked consumer')
    link_path = Path(control['link_control'])
    if digest(link_path) != control['link_control_sha256']:
        raise RuntimeError('Exact link control identity changed')
    link = json.loads(link_path.read_text())
    units, consumers, excluded = select_units()
    if consumers != control['header_consumers'] or excluded != control['excluded_unlinked_probe_objects']:
        raise RuntimeError('Affected header consumers changed')
    old_units = control['units']
    if [(u['build'], u['target'], u['archive'], u['dependency_paths']) for u in units] != [
            (u['build'], u['target'], u['archive'], u['dependency_paths']) for u in old_units]:
        raise RuntimeError('Recorded dependency or archive scope changed')
    expected = dict(control['baseline_dependency_sha256'])
    for relative in CHANGED:
        p = str((ROOT / relative).resolve())
        if p not in expected or expected[p] == declared[relative]:
            raise RuntimeError('Expected a reviewed source change: ' + relative)
        expected[p] = declared[relative]
    for relative in ADDED:
        p = str((ROOT / relative).resolve())
        if p in expected:
            raise RuntimeError('Declared added header already existed in dependency closure')
        expected[p] = declared[relative]
    watched = {**control['watched_input_sha256'], **expected,
               str(args.control): digest(args.control), str(args.source_manifest): digest(args.source_manifest)}
    for archive in link['archives']:
        if archive['ordered_member_payloads_match_expected'] is not True:
            raise RuntimeError('Unverified reconstructed OSG archive')
        watched[archive['path']] = archive['sha256']
    verify(watched)
    for old in old_units:
        if rule(Path(old['build']), old['target']) != old['original_compile_command']:
            raise RuntimeError('Compiler rule changed since control')
    output.mkdir(parents=True)
    objects = output / 'objects'
    objects.mkdir()
    report = {'work_package': 'WP-1319', 'control': str(args.control), 'control_sha256': digest(args.control),
              'source_manifest': str(args.source_manifest), 'source_manifest_sha256': digest(args.source_manifest),
              'expected_source_and_dependency_sha256': expected, 'source_compile_scope': consumers,
              'excluded_unlinked_probe_objects': excluded, 'units': [], 'archives': [],
              'all_consumers_compiled': False, 'link_passed': False, 'inputs_unchanged': False,
              'hardware_package_promoted': False}
    temporary_archives = []
    try:
        backend_header = str((ROOT / HEADERS[1]).resolve())
        added = {str((ROOT / relative).resolve()) for relative in ADDED}
        for index, old in enumerate(old_units):
            build = Path(old['build'])
            directory = objects / str(index)
            directory.mkdir()
            candidate = directory / Path(old['original_object']).name
            command = isolated_compile(old['original_compile_command'], candidate)
            print('WP1319_CANDIDATE_COMPILE_BEGIN index=' + str(index) + ' target=' + old['target'], flush=True)
            subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
            expected_paths = set(old['dependency_paths'])
            if backend_header in expected_paths:
                expected_paths.update(added)
            actual_paths = compiled_dependencies(candidate)
            if actual_paths != expected_paths:
                raise RuntimeError('Actual dependency closure changed: extra=' + str(actual_paths - expected_paths)
                                   + ' missing=' + str(expected_paths - actual_paths))
            record = {'build': old['build'], 'target': old['target'], 'archive': old['archive'],
                      'original_object': old['original_object'], 'original_sha256': old['original_object_sha256'],
                      'candidate_object': str(candidate), 'candidate_sha256': digest(candidate),
                      'compile_command': command, 'generated_dependency_closure_matched': True,
                      'dependency_paths': sorted(actual_paths)}
            watched[str(candidate)] = record['candidate_sha256']
            record['generated_dependencies_sha256'] = digest(Path(str(candidate) + '.d'))
            watched[str(candidate) + '.d'] = record['generated_dependencies_sha256']
            report['units'].append(record)
            print('WP1319_CANDIDATE_COMPILE_PASS index=' + str(index) + ' sha256=' + record['candidate_sha256'], flush=True)
        report['all_consumers_compiled'] = True
        verify(watched)
        command = list(link['control_link_command'])
        for original in sorted({u['archive'] for u in report['units'] if u['archive']}):
            source = Path(original)
            replacements = [u for u in report['units'] if u['archive'] == original]
            original_members = archive_members(source)
            changed = {Path(u['candidate_object']).name: u for u in replacements}
            if len(changed) != len(replacements):
                raise RuntimeError('Duplicate replacement archive member')
            for member, unit in changed.items():
                if [sha for name, sha in original_members if name == member] != [unit['original_sha256']]:
                    raise RuntimeError('Original archive member identity drifted')
            archive = output / (('rsx-' if Path(replacements[0]['build']) == RSX else 'engine-') + source.name)
            shutil.copyfile(source, archive)
            temporary_archives.append(archive)
            ar = Path(replacements[0]['compile_command'][0]).with_name('ppu-ar')
            subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in replacements], check=True)
            expected_members = [(name, changed[name]['candidate_sha256'] if name in changed else sha)
                                for name, sha in original_members]
            if archive_members(archive) != expected_members:
                raise RuntimeError('Unintended archive member change')
            report['archives'].append({'original': original, 'candidate': str(archive),
                                      'candidate_sha256': digest(archive), 'replaced_members': sorted(changed),
                                      'unchanged_other_member_count': len(original_members) - len(changed),
                                      'ordered_member_payloads_verified': True})
            watched[str(archive)] = report['archives'][-1]['candidate_sha256']
            replace_link_input(command, source, archive)
        for unit in report['units']:
            if not unit['archive']:
                replace_link_input(command, Path(unit['original_object']), Path(unit['candidate_object']))
        raw = output / 'openmw-wp1319-v1-raw.elf'
        if command.count('-o') != 1:
            raise RuntimeError('Unexpected raw output rule')
        command[command.index('-o') + 1] = str(raw)
        report['link_command'] = command
        print('WP1319_CANDIDATE_LINK_BEGIN compiled_consumers=16', flush=True)
        environment = sdk_environment(command)
        environment.update(link['sdk_environment'])
        subprocess.run(command, cwd=ENGINE, env=environment, check=True)
        report['raw_sha256'] = digest(raw)
        report['raw_bytes'] = raw.stat().st_size
        for name in ('PARTICLE-SOURCE-RESTORATION-SHA256SUMS', 'TRANSPARENT-SOURCE-RESTORATION-SHA256SUMS'):
            shutil.copyfile(args.native_control / name, output / name)
        report['link_passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, sha in watched.items() if digest(Path(p)) != sha]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed during candidate production')
    # Keep only replacement objects plus the final executable. Original archives
    # and verified unchanged members remain in the authoritative build tree.
    for archive in temporary_archives:
        archive.unlink()
    print('WP1319_CANDIDATE_LINK_PASS sha256=' + report['raw_sha256'], flush=True)


if __name__ == '__main__':
    main()

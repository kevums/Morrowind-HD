#!/usr/bin/env python3
"""Reproduce every linked catalog/backend consumer before the additive fog change."""
import argparse
import json
import os
import subprocess
from pathlib import Path

from compile_native_world_unit_wp1317 import TARGET as BRIDGE, CENSUS, compiled_dependencies
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members, check_restoration
from verify_restoration_manifest_wp1316 import digest


ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path('/home/kevums/.cache/openmw-ps3/wp1064-minsizerel/build')
RSX = Path('/home/kevums/.cache/openmw-ps3/wp932-rsx')
HEADERS = ('platform/ps3/shader_pack/ShaderPermutationCatalog.hpp',
           'platform/ps3/rsx/RsxNativeWorldBackend.hpp')
PROBES = {'platform/ps3/rsx/CMakeFiles/openmw_ps3_' + name + '.dir/' + source + '.cpp.obj'
          for name, source in (('cadence_probe', 'cadence_probe_main'),
                               ('combined_load_probe', 'combined_load_probe_main'), ('rsx_probe', 'probe_main'))}


def recorded_dependencies(build):
    result, target = {}, None
    with subprocess.Popen(['ninja', '-C', str(build), '-t', 'deps'], text=True, stdout=subprocess.PIPE) as process:
        for line in process.stdout:
            if ': #deps ' in line and not line.startswith('    '):
                target = line.split(': #deps ', 1)[0]
                result[target] = {'valid': '(VALID)' in line, 'paths': set()}
            elif line.startswith('    ') and target is not None:
                p = Path(line.strip())
                result[target]['paths'].add(str((p if p.is_absolute() else build / p).resolve()))
        if process.wait() != 0:
            raise RuntimeError('Could not read Ninja dependencies')
    return result


def sdk_environment(command):
    sdk = Path(command[0]).parents[2]
    environment = dict(os.environ)
    environment.update(PS3DEV=str(sdk), PSL1GHT=str(sdk))
    environment['PATH'] = str(sdk / 'bin') + ':' + str(sdk / 'ppu/bin') + ':' + environment.get('PATH', '')
    return environment


def isolated_compile(command, output):
    command = list(command)
    for flag, value in (('-o', output), ('-MF', Path(str(output) + '.d')), ('-MT', output)):
        if command.count(flag) != 1:
            raise RuntimeError('Unexpected compiler output flag ' + flag)
        command[command.index(flag) + 1] = str(value)
    return command


def select_units():
    units, consumers, excluded = [], {}, []
    for build in (ENGINE, RSX):
        records = recorded_dependencies(build)
        requested = set()
        for relative in HEADERS:
            path = str((ROOT / relative).resolve())
            targets = sorted(target for target, data in records.items() if path in data['paths'])
            consumers[str(build) + ':' + relative] = targets
            requested.update(targets)
        for target in sorted(requested):
            if not records[target]['valid']:
                raise RuntimeError('Stale recorded dependency entry: ' + target)
            if build == RSX and target in PROBES:
                excluded.append(str(build / target))
                continue
            if build == RSX and 'CMakeFiles/openmw_ps3_rsx_runtime.dir/' in target:
                archive = build / 'platform/ps3/rsx/libopenmw_ps3_rsx_runtime.a'
            elif build == ENGINE and target.startswith('components/CMakeFiles/components.dir/'):
                archive = build / 'components/libcomponents.a'
            elif build == ENGINE and target.startswith('apps/openmw/CMakeFiles/openmw.dir/'):
                archive = None
            else:
                raise RuntimeError('Unexpected affected target: ' + target)
            units.append({'build': str(build), 'target': target, 'archive': str(archive) if archive else None,
                          'dependency_paths': sorted(records[target]['paths'])})
    if len(units) != 16 or len(excluded) != 3:
        raise RuntimeError('Affected consumer set changed; review all new consumers')
    return units, consumers, excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--link-control', type=Path, required=True)
    parser.add_argument('--bridge-control', type=Path, required=True)
    parser.add_argument('--restoration-report', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists():
        parser.error('Control output must be new')
    link = json.loads(args.link_control.read_text())
    bridge = json.loads(args.bridge_control.read_text())
    protected = check_restoration(json.loads(args.restoration_report.read_text()))
    if link.get('baseline_reproduced_exactly') is not True or link.get('authoritative_inputs_unchanged') is not True \
            or link.get('actual_raw_sha256') != '793049fd9ef1c3e88de4652d79d95248561af7b99f2125d68983dc362b9168dd':
        raise RuntimeError('Missing exact WP1316 link control')
    if bridge.get('object_reproduced_exactly') is not True or bridge.get('inputs_unchanged') is not True \
            or bridge.get('mode') != 'unchanged-control' \
            or digest(Path(bridge['object'])) != bridge['original_object_sha256']:
        raise RuntimeError('Missing exact unchanged bridge object control')
    units, consumers, excluded = select_units()
    current_dependencies = {p: digest(Path(p)) for p in sorted({p for u in units for p in u['dependency_paths']})}
    baseline_dependencies = dict(current_dependencies)
    census = str((ROOT / CENSUS).resolve())
    baseline_dependencies[census] = bridge['dependency_sha256'][census]
    watched = {**link['explicit_input_hashes'], **protected, **current_dependencies}
    for p in (args.link_control, args.bridge_control, args.restoration_report, Path(bridge['object'])):
        watched[str(p)] = digest(p)
    for build in (ENGINE, RSX):
        for name in ('build.ninja', '.ninja_deps', '.ninja_log'):
            p = build / name
            watched[str(p)] = digest(p)
    archives = {}
    for unit in units:
        build, target = Path(unit['build']), unit['target']
        command = rule(build, target)
        if command[command.index('-o') + 1] != target:
            raise RuntimeError('Unexpected original object selection')
        original = build / target
        unit.update(original_object=str(original), original_object_sha256=digest(original),
                    original_compile_command=command, control_reproduced_exactly=False)
        watched[str(original)] = unit['original_object_sha256']
        if unit['archive']:
            archive = Path(unit['archive'])
            if str(archive) not in link['explicit_input_hashes']:
                raise RuntimeError('Affected archive is not an exact baseline link input')
            if str(archive) not in archives:
                archives[str(archive)] = archive_members(archive)
            if [sha for name, sha in archives[str(archive)] if name == original.name] != [unit['original_object_sha256']]:
                raise RuntimeError('Original object is not the unique matching archive member')
        elif str(original) not in link['explicit_input_hashes']:
            raise RuntimeError('Direct affected object is not an exact baseline link input')
    for p, sha in watched.items():
        if digest(Path(p)) != sha:
            raise RuntimeError('Baseline input identity drifted: ' + p)
    output.mkdir(parents=True)
    report = {'work_package': 'WP-1319', 'mode': 'unchanged-control', 'units': units,
              'header_consumers': consumers, 'excluded_unlinked_probe_objects': excluded,
              'baseline_dependency_sha256': baseline_dependencies, 'observed_dependency_sha256': current_dependencies,
              'watched_input_sha256': watched, 'all_controls_reproduced_exactly': False, 'inputs_unchanged': False,
              'link_control': str(args.link_control), 'link_control_sha256': digest(args.link_control),
              'bridge_control': str(args.bridge_control), 'bridge_control_sha256': digest(args.bridge_control)}
    try:
        for index, unit in enumerate(units):
            build, target = Path(unit['build']), unit['target']
            if target == BRIDGE and build == ENGINE:
                expected = dict(bridge['dependency_sha256'])
                expected[census] = current_dependencies[census]
                actual = {p: current_dependencies[p] for p in unit['dependency_paths']}
                if expected != actual or unit['original_compile_command'] != bridge['original_compile_command'] \
                        or unit['original_object_sha256'] != bridge['original_object_sha256']:
                    raise RuntimeError('Existing bridge control does not match unchanged non-census inputs')
                unit['control_reused_from'] = str(args.bridge_control)
            else:
                object_path = output / (str(index) + '-' + Path(target).name)
                command = isolated_compile(unit['original_compile_command'], object_path)
                print('WP1319_CONTROL_COMPILE_BEGIN index=' + str(index) + ' target=' + target, flush=True)
                subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
                if compiled_dependencies(object_path) != set(unit['dependency_paths']):
                    raise RuntimeError('Actual compilation dependency closure changed')
                unit['control_object_sha256'] = digest(object_path)
                if unit['control_object_sha256'] != unit['original_object_sha256']:
                    raise RuntimeError('Unchanged source does not reproduce original object: ' + target)
                # Original bytes remain at the authoritative object path.
                object_path.unlink()
                Path(str(object_path) + '.d').unlink()
            unit['control_reproduced_exactly'] = True
            print('WP1319_CONTROL_COMPILE_PASS index=' + str(index) + ' sha256=' + unit['original_object_sha256'], flush=True)
        report['all_controls_reproduced_exactly'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, sha in watched.items() if digest(Path(p)) != sha]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'control-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if not report['inputs_unchanged']:
        raise RuntimeError('An authoritative input changed during control compilation')
    print('WP1319_ALL_CONTROLS_PASS units=' + str(len(units)), flush=True)


if __name__ == '__main__':
    main()

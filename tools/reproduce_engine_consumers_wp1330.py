#!/usr/bin/env python3
"""Reproduce all newly affected engine objects from retained production source."""
import argparse
import json
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from plan_first_person_native_build_wp1329 import baseline_and_link, select_units
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine-source', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    baseline, _, _ = baseline_and_link()
    units, _, _ = select_units(baseline)
    units = [u for u in units if '/openmw-lib.dir/' in u['target']]
    if len(units) != 15: raise RuntimeError('Expected all 15 newly affected engine consumers')
    first = ['npcanimation.cpp.obj', 'scene.cpp.obj', 'transparentpass.cpp.obj', 'postprocessor.cpp.obj', 'windowmanagerimp.cpp.obj']
    units.sort(key=lambda u: first.index(Path(u['target']).name) if Path(u['target']).name in first else len(first))
    archive = ENGINE / 'apps/openmw/libopenmw-lib.a'
    members = archive_members(archive)
    for u in units:
        name = Path(u['original_object']).name
        if [h for n, h in members if n == name] != [u['original_sha256']]:
            raise RuntimeError('Original engine archive/object mismatch: ' + name)
    source = EngineSourceTransaction(args.engine_source)
    watched = {str(archive): digest(archive), str(source.path): digest(source.path),
        str(Path(__file__).resolve()): digest(Path(__file__).resolve()), str(ENGINE / 'build.ninja'): digest(ENGINE / 'build.ninja')}
    for u in units: watched[u['original_object']] = u['original_sha256']
    output.mkdir(parents=True)
    report = dict(work_package='WP-1330', scope='unchanged engine controls', source_identity=str(source.path),
        source_identity_sha256=digest(source.path), expected_units=15, units=[], passed=False,
        inputs_unchanged=False, source_restored=False, expected_dependency_sha256={})
    def save(): (output / 'engine-control.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    try:
        with source:
            watched.update(source.expected)
            for index, u in enumerate(units):
                directory = output / 'objects' / str(index)
                directory.mkdir(parents=True)
                obj = directory / Path(u['target']).name
                command = isolated_compile(rule(ENGINE, u['target']), obj)
                watched[command[0]] = digest(Path(command[0]))
                preflight = isolated_compile(rule(ENGINE, u['target']), directory / 'dependency-only.o')
                if preflight.count('-MD') != 1: raise RuntimeError('Missing native dependency flag')
                preflight[preflight.index('-MD')] = '-M'
                print('WP1330_ENGINE_CONTROL_BEGIN index=' + str(index) + ' name=' + obj.name, flush=True)
                subprocess.run(preflight, cwd=ENGINE, env=sdk_environment(preflight), check=True)
                dependencies = compiled_dependencies(directory / 'dependency-only.o')
                for p in dependencies:
                    if p not in watched: watched[p] = digest(Path(p))
                verify(watched)
                subprocess.run(command, cwd=ENGINE, env=sdk_environment(command), check=True)
                if compiled_dependencies(obj) != dependencies: raise RuntimeError('Native dependency closure changed')
                entry = dict(u, control_object=str(obj), control_sha256=digest(obj), compile_command=command,
                    dependency_paths=sorted(dependencies), dependency_file_sha256=digest(Path(str(obj) + '.d')),
                    reproduced_exactly=digest(obj) == u['original_sha256'])
                report['units'].append(entry)
                report['expected_dependency_sha256'].update({p: watched[p] for p in dependencies})
                save()
                if not entry['reproduced_exactly']: raise RuntimeError('Engine object does not reproduce: ' + obj.name)
                print('WP1330_ENGINE_CONTROL_PASS index=' + str(index) + ' sha256=' + entry['control_sha256'], flush=True)
            verify(watched)
            report['inputs_unchanged'] = True
            report['passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['source_restored'] = source.restored
        report['active_source_changed'] = source.changed
        # Sources are restored by this point; explicit compiler/archive/object
        # inputs must still match, independently of the active-source check.
        verify({p: h for p, h in watched.items() if p not in source.expected})
        save()
    print('WP1330_ENGINE_CONTROLS_COMPLETE reproduced=15 originals_restored=39', flush=True)


if __name__ == '__main__':
    main()

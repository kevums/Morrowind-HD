#!/usr/bin/env python3
"""Reproduce the original engine window consumer before changing resolution setup."""
import argparse
import json
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, isolated_compile, sdk_environment
from engine_source_transaction_wp1330 import EngineSourceTransaction
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

TARGET = 'apps/openmw/CMakeFiles/openmw-lib.dir/engine.cpp.obj'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    source = EngineSourceTransaction(ROOT / 'artifacts/diagnostics/wp1330-engine-source-v1/source-identity.json')
    original = ENGINE / TARGET
    archive = ENGINE / 'apps/openmw/libopenmw-lib.a'
    original_sha = digest(original)
    if [h for n,h in archive_members(archive) if n == original.name] != [original_sha]:
        raise RuntimeError('Original engine archive member differs')
    watched = {str(p):digest(p) for p in (archive,original,source.path,Path(__file__).resolve(),ENGINE/'build.ninja')}
    output.mkdir(parents=True)
    report = dict(work_package='WP-1332', scope='unchanged window engine control',
        source_identity=str(source.path),source_identity_sha256=digest(source.path),
        passed=False,inputs_unchanged=False,source_restored=False,expected_dependency_sha256={})
    def save(): (output/'engine-control.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    try:
        with source:
            watched.update(source.expected)
            obj = output/original.name
            command = isolated_compile(rule(ENGINE,TARGET),obj)
            watched[command[0]] = digest(Path(command[0]))
            probe_obj = output/'dependency-only.o'
            probe = isolated_compile(rule(ENGINE,TARGET),probe_obj)
            if probe.count('-MD') != 1: raise RuntimeError('Missing dependency flag')
            probe[probe.index('-MD')] = '-M'
            subprocess.run(probe,cwd=ENGINE,env=sdk_environment(probe),check=True)
            deps = compiled_dependencies(probe_obj)
            for p in deps:
                if p not in watched: watched[p] = digest(Path(p))
            verify(watched)
            print('WP1332_ENGINE_CONTROL_BEGIN',flush=True)
            subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),check=True)
            if compiled_dependencies(obj) != deps: raise RuntimeError('Dependency closure changed')
            report['unit'] = dict(build=str(ENGINE),target=TARGET,archive=str(archive),
                original_object=str(original),original_sha256=original_sha,control_object=str(obj),
                control_sha256=digest(obj),compile_command=command,dependency_paths=sorted(deps),
                dependency_file_sha256=digest(Path(str(obj)+'.d')),reproduced_exactly=digest(obj)==original_sha)
            report['expected_dependency_sha256'] = {p:watched[p] for p in sorted(deps)}
            if not report['unit']['reproduced_exactly']: raise RuntimeError('Window engine object does not reproduce')
            verify(watched)
            report.update(passed=True,inputs_unchanged=True)
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['source_restored'] = source.restored
        report['active_source_changed'] = source.changed
        verify({p:h for p,h in watched.items() if p not in source.expected})
        report['verified_inputs_sha256'] = {p:h for p,h in watched.items() if p not in source.expected}
        save()
    print('WP1332_ENGINE_CONTROL_PASS sha256='+report['unit']['control_sha256'],flush=True)


if __name__ == '__main__':
    main()

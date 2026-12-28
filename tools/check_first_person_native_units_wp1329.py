#!/usr/bin/env python3
"""PS3 compiler checks only; these objects must not be used as a linked candidate."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from build_additive_fog_candidate_wp1319 import verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, ENGINE, RSX, isolated_compile, sdk_environment
from plan_first_person_native_build_wp1329 import SOURCE, BASELINE, BASELINE_SHA, ENGINE_FILES, PATCHES
from relink_scene_heap_census_wp1313 import rule
from verify_restoration_manifest_wp1316 import digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--source-manifest', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_root.resolve()
    if output.exists(): parser.error('Output must be new')
    manifest_path = args.source_manifest.resolve(strict=True)
    manifest = json.loads(manifest_path.read_bytes())
    if digest(BASELINE) != BASELINE_SHA: raise RuntimeError('WP1325 native identity changed')
    baseline = json.loads(BASELINE.read_bytes())
    declared = {str((ROOT / p).resolve()): h for p, h in manifest['source_sha256'].items()}
    originals = {str(SOURCE / p): h for p, h in manifest['engine_original_sha256'].items()}
    if set(originals) != {str(SOURCE / p) for p in ENGINE_FILES}: raise RuntimeError('Unexpected engine source scope')
    restoration_path = ROOT / 'reports/renderer/wp1316-restoration-expected-v2.json'
    if digest(restoration_path) != 'f204656dfae179ce7b2acb87dc51f641bd85d3e713e62383c254fbc938eb1ed0':
        raise RuntimeError('Protected original manifest changed')
    protected = {r['path']: r['expected_sha256'] for r in json.loads(restoration_path.read_bytes())['files']}
    if len(protected) != 39: raise RuntimeError('Expected 39 protected originals')
    watched = {**protected, **declared, **originals,
        str(BASELINE): BASELINE_SHA, str(manifest_path): digest(manifest_path),
        str(Path(__file__).resolve()): digest(Path(__file__).resolve())}
    selected = [(Path(u['build']), u['target']) for u in baseline['units']
        if Path(u['target']).name in {'OsgRenderLeafBridge.cpp.obj', 'OsgNativeWorldBridge.cpp.obj', 'RsxRenderDevice.cpp.obj'}]
    selected += [(ENGINE, 'apps/openmw/CMakeFiles/openmw-lib.dir/mwrender/' + p + '.cpp.obj')
        for p in ('npcanimation', 'transparentpass')]
    if len(selected) != 5: raise RuntimeError('Unexpected compiler check set')
    for build, target in selected:
        watched[str(build / target)] = digest(build / target)
        watched[str(build / 'build.ninja')] = digest(build / 'build.ninja')
    patches = [ROOT / 'overlays/openmw-0.51.0' / p for p in PATCHES]
    for patch in patches: watched[str(patch)] = digest(patch)
    verify(watched)
    output.mkdir(parents=True)
    backup = output / 'engine-originals'
    applied = output / 'engine-applied'
    backup.mkdir()
    applied.mkdir()
    for i, p in enumerate(originals): shutil.copy2(p, backup / str(i))
    report = dict(work_package='WP-1329', scope='compile-only', units=[], passed=False,
        all_link_consumers_compiled=False, link_passed=False, hardware_package_promoted=False,
        source_manifest=str(manifest_path), source_manifest_sha256=digest(manifest_path),
        engine_original_sha256=originals, protected_original_sha256=protected,
        note='Engine files use restored source plus WP1315/WP1329 for compiler compatibility only. A production link requires the cumulative retained source overlays and original-object controls.')
    def save(): (output / 'compiler-check.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    try:
        for patch in patches:
            subprocess.run(['git', '-C', str(SOURCE), 'apply', '--check', '--recount', str(patch)], check=True)
            subprocess.run(['git', '-C', str(SOURCE), 'apply', '--recount', str(patch)], check=True)
        report['engine_applied_copies'] = {}
        for i, p in enumerate(originals):
            h = digest(Path(p))
            if h == originals[p]: raise RuntimeError('Overlay did not apply')
            watched[p] = h
            shutil.copy2(p, applied / str(i))
            report['engine_applied_copies'][p] = dict(path=str(applied / str(i)), sha256=h)
        for index, (build, target) in enumerate(selected):
            directory = output / 'objects' / str(index)
            directory.mkdir(parents=True)
            obj = directory / Path(target).name
            command = isolated_compile(rule(build, target), obj)
            watched[command[0]] = digest(Path(command[0]))
            preflight = isolated_compile(rule(build, target), directory / 'dependency-only.o')
            if preflight.count('-MD') != 1: raise RuntimeError('Missing dependency flag')
            preflight[preflight.index('-MD')] = '-M'
            print('WP1329_COMPILER_CHECK_BEGIN ' + target, flush=True)
            subprocess.run(preflight, cwd=build, env=sdk_environment(preflight), check=True)
            dependencies = compiled_dependencies(directory / 'dependency-only.o')
            for p in dependencies:
                if p not in watched: watched[p] = digest(Path(p))
            verify(watched)
            subprocess.run(command, cwd=build, env=sdk_environment(command), check=True)
            if compiled_dependencies(obj) != dependencies: raise RuntimeError('Actual dependency closure drifted')
            report['units'].append(dict(target=target, build=str(build), command=command,
                object=str(obj), object_sha256=digest(obj), dependency_file_sha256=digest(Path(str(obj) + '.d')),
                dependency_sha256={p: watched[p] for p in sorted(dependencies)}))
            save()
            print('WP1329_COMPILER_CHECK_PASS ' + target, flush=True)
        verify(watched)
        report['passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        for i, p in enumerate(originals): shutil.copy2(backup / str(i), p)
        report['source_restored'] = all(digest(Path(p)) == h for p, h in originals.items())
        report['protected_originals_restored'] = all(digest(Path(p)) == h for p, h in protected.items())
        save()
    if not report['inputs_unchanged'] or not report['source_restored'] or not report['protected_originals_restored']:
        raise RuntimeError('Input drift or restoration failure')
    print('WP1329_COMPILER_CHECK_COMPLETE units=5 linked=0 protected_originals=39', flush=True)


if __name__ == '__main__':
    main()

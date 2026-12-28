#!/usr/bin/env python3
"""Build isolated depth probes from the verified WP1325 native RSX members."""
import argparse
import copy
import json
from pathlib import Path
import shlex
import shutil
import subprocess

from build_additive_fog_candidate_wp1319 import verify
from compile_native_world_unit_wp1317 import compiled_dependencies
from control_additive_fog_units_wp1319 import ROOT, RSX, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule
from reproduce_native_link_wp1316 import archive_members
from verify_restoration_manifest_wp1316 import digest

BASELINE_SHA = '91214214f807b18837d0f7ccb7cba8e5b9fc0d59df67d1ed5e1b4f8378504fd8'
ARCHIVE_SHA = '4161dd8b8a3d9579faf2fc50de4d2b2785f25b1b074e169cd03d3cc9675a8aee'
CHANGED = {'platform/ps3/rsx/' + name for name in
           ('RsxRenderDevice.cpp', 'RsxRenderDevice.hpp', 'RsxNativeWorldBackend.cpp', 'RsxNativeWorldBackend.hpp')}
ADDED = {'platform/ps3/renderer/NativeFirstPersonTargets.hpp', 'platform/ps3/rsx/first_person_probe_main.cpp'}
RUNTIME = Path('/home/kevums/.cache/openmw-ps3/wp962-128k-heap-region-runtime-prefix')
RUNTIME_HASHES = {'lv2-crt0.o': '0335bf2c502da7bba637276d9a38b6951bdf548beff0ab1d3fd84811af93e124',
                  'libc.a': '2633cc09da7dab23409e5471237743ebc9fa8ee1466346e1a7ff4c151fd17e13',
                  'librt.a': '5b8759f213fcbc44e18678c56f4e49c014804fe81bd4998a52cf788341520201'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--source-manifest', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--probe-kind', choices=('depth-targets', 'color-visibility'), default='depth-targets')
    args = parser.parse_args()
    baseline_path = args.baseline.resolve(strict=True)
    if digest(baseline_path) != BASELINE_SHA:
        raise RuntimeError('WP1325 baseline identity changed')
    baseline = json.loads(baseline_path.read_bytes())
    if digest(baseline_path.parent / 'openmw-wp1325-v1-raw.elf') != baseline['raw_sha256']:
        raise RuntimeError('WP1325 raw executable changed')
    manifest = json.loads(args.source_manifest.read_bytes())['source_sha256']
    if set(manifest) != CHANGED | ADDED:
        raise RuntimeError('Unexpected native source set')
    expected = dict(baseline['expected_source_and_dependency_sha256'])
    expected.update({str((ROOT / p).resolve()): h for p, h in manifest.items()})
    watched = {**expected, str(baseline_path): BASELINE_SHA,
               str(args.source_manifest.resolve()): digest(args.source_manifest)}
    watched.update({str(RUNTIME / name): value for name, value in RUNTIME_HASHES.items()})
    units = copy.deepcopy([u for u in baseline['units'] if Path(u['build']) == RSX])
    if len(units) != 5:
        raise RuntimeError('Expected five retained native RSX members')
    archive_source = Path(units[0]['archive'])
    watched[str(archive_source)] = ARCHIVE_SHA
    for u in units:
        watched[u['candidate_object']] = u['candidate_sha256']
        watched[u['candidate_object'] + '.d'] = u['generated_dependencies_sha256']
        watched[u['original_object']] = u['original_sha256']
    verify(watched)
    output = args.output_root.resolve()
    output.mkdir(parents=True, exist_ok=False)
    report = dict(work_package='WP-1326', baseline=str(baseline_path), baseline_sha256=BASELINE_SHA,
                  source_manifest=str(args.source_manifest.resolve()), source_manifest_sha256=digest(args.source_manifest),
                  expected_source_and_dependency_sha256=expected, units=units, probes=[], passed=False,
                  probe_kind=args.probe_kind)

    def compile_unit(command, obj):
        obj.parent.mkdir(parents=True, exist_ok=True)
        preflight = isolated_compile(command, obj.parent / 'dependency-only.o')
        preflight[preflight.index('-MD')] = '-M'
        subprocess.run(preflight, cwd=RSX, env=sdk_environment(preflight), check=True)
        dependencies = compiled_dependencies(obj.parent / 'dependency-only.o')
        for p in dependencies:
            if p not in expected or digest(Path(p)) != expected[p]:
                raise RuntimeError('Unpinned dependency: ' + p)
        command = isolated_compile(command, obj)
        subprocess.run(command, cwd=RSX, env=sdk_environment(command), check=True)
        if compiled_dependencies(obj) != dependencies:
            raise RuntimeError('Actual dependency closure differs from preflight')
        return command, sorted(dependencies)

    archive = output / 'libopenmw_ps3_rsx_runtime.a'
    try:
        for u in units:
            if Path(u['target']).name not in {'LegacyGlRsxCommandSink.cpp.obj', 'RsxNativeWorldBackend.cpp.obj', 'RsxRenderDevice.cpp.obj'}:
                continue
            obj = output / 'objects' / Path(u['target']).name
            print('WP1326_COMPILE_BEGIN ' + obj.name, flush=True)
            command, dependencies = compile_unit(rule(RSX, u['target']), obj)
            u.update(candidate_object=str(obj), candidate_sha256=digest(obj), compile_command=command,
                     dependency_paths=dependencies, generated_dependencies_sha256=digest(Path(str(obj) + '.d')))
            print('WP1326_COMPILE_PASS ' + obj.name, flush=True)
        old_members = archive_members(archive_source)
        replacements = {Path(u['candidate_object']).name: u for u in units}
        for name, u in replacements.items():
            if [h for n, h in old_members if n == name] != [u['original_sha256']]:
                raise RuntimeError('Original member changed: ' + name)
        shutil.copyfile(archive_source, archive)
        ar = Path(units[0]['compile_command'][0]).with_name('ppu-ar')
        subprocess.run([str(ar), 'rD', str(archive)] + [u['candidate_object'] for u in units], check=True)
        if archive_members(archive) != [(n, replacements[n]['candidate_sha256'] if n in replacements else h) for n, h in old_members]:
            raise RuntimeError('Unexpected archive payload change')
        report['ordered_archive_payloads_verified'] = True
        report['archive_sha256'] = digest(archive)
        commands = subprocess.check_output(['ninja', '-C', str(RSX), '-t', 'commands', 'openmw_ps3_rsx_probe'], text=True).splitlines()
        original_link = shlex.split(commands[-1])
        if original_link[:2] != [':', '&&'] or original_link[-2:] != ['&&', ':']:
            raise RuntimeError('Unexpected original probe link wrapper')
        original_link = original_link[2:-2]
        original_target = 'platform/ps3/rsx/CMakeFiles/openmw_ps3_rsx_probe.dir/probe_main.cpp.obj'
        original_compile = rule(RSX, original_target)
        report['original_probe_compile'] = original_compile
        report['original_probe_link'] = original_link
        for profile in (0, 2, 4):
            directory = output / ('profile-' + str(profile))
            command = list(original_compile)
            command[command.index('-c') + 1] = str(ROOT / 'platform/ps3/rsx/first_person_probe_main.cpp')
            command.append('-DOPENMW_PS3_FIRST_PERSON_PROBE_PROFILE=' + str(profile))
            if args.probe_kind == 'color-visibility':
                command.append('-DOPENMW_PS3_COLOR_VISIBILITY_PROBE=1')
            obj = directory / 'first_person_probe_main.cpp.obj'
            command, dependencies = compile_unit(command, obj)
            raw = directory / 'first-person-raw.elf'
            link = list(original_link)
            link[link.index(original_target)] = str(obj)
            link[link.index('platform/ps3/rsx/libopenmw_ps3_rsx_runtime.a')] = str(archive)
            link[link.index('-o') + 1] = str(raw)
            link = [('-Wl,-Map,' + str(directory / 'first-person.map')) if arg.startswith('-Wl,-Map,') else arg for arg in link]
            # Match the game's verified CRT/allocator runtime without mutating the SDK.
            link[1:1] = ['-B' + str(RUNTIME) + '/', '-L' + str(RUNTIME)]
            subprocess.run(link, cwd=RSX, env=sdk_environment(link), check=True)
            report['probes'].append(dict(profile=profile, object=str(obj), object_sha256=digest(obj),
                                         dependencies=dependencies, compile_command=command, link_command=link,
                                         raw=str(raw), raw_sha256=digest(raw), raw_bytes=raw.stat().st_size))
            print('WP1326_PROBE_LINK_PASS profile=' + str(profile), flush=True)
        verify(watched)
        report['passed'] = True
    except Exception as error:
        report['error'] = str(error)
        raise
    finally:
        report['changed_inputs'] = [p for p, h in watched.items() if digest(Path(p)) != h]
        report['inputs_unchanged'] = not report['changed_inputs']
        (output / 'candidate-identity.json').write_bytes((json.dumps(report, indent=2) + '\n').encode())
    if report['changed_inputs']:
        raise RuntimeError('An authoritative input changed')
    archive.unlink()
    print('WP1326_NATIVE_PROBES_PASS profiles=3', flush=True)


if __name__ == '__main__':
    main()

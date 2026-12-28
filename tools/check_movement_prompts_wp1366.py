#!/usr/bin/env python3
"""Exercise exact engine lookup bodies against real OICS input channels."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_movement_prompts_wp1366 import ROOT, ENGINE

SDL = Path('/home/kevums/.cache/openmw-ps3/sdl2-psl1ght-wp1054-source-v2')
HOST_CONFIG = Path('/home/kevums/.cache/openmw-ps3/wp1312-sdl-core-host-v1/build/sdl/include-config-release/SDL2/SDL_config.h')
MYGUI = Path('/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output-root', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_root.resolve(); assert not out.exists(); out.mkdir(parents=True)
    checked = {}
    def watch(path, expected=None):
        p = Path(path).resolve(strict=True); h = hashlib.sha256(p.read_bytes()).hexdigest()
        assert expected is None or expected == h, str(p)
        checked[str(p)] = h
        return p
    manifest_path = watch(args.source_root/'source-manifest.json')
    manifest = json.loads(manifest_path.read_bytes()); assert manifest['work_package'] == 'WP-1366'
    watch(manifest['preparer'], manifest['preparer_sha256'])
    for row in manifest['files']:
        for role in ('original', 'control', 'candidate'): watch(row[role], row[role+'_sha256'])
    for path, row in manifest['helpers'].items():
        watch(path, row['sha256']); watch(row['candidate'], row['sha256'])
    watch(__file__)
    harness = watch(ROOT/'tests/input/controller_movement_names_wp1366.cpp')
    sdl_names = watch(ENGINE/'components/sdlutil/sdlmappings.cpp').read_text()
    sdl_body = out/'sdl-names.inc'
    sdl_body.write_text(sdl_names[sdl_names.index('    std::string sdlControllerButtonToString('):
        sdl_names.index('    MyGUI::MouseButton sdlMouseButtonToMyGui(')])
    watch(sdl_body)
    oics = ENGINE/'extern/oics'
    includes = [args.source_root.resolve()/'candidate', ROOT, ENGINE, oics/'include', oics/'include/oics',
        oics/'tinyxml', SDL/'include', MYGUI]
    common = ['g++', '-std=c++20', '-O1', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer',
        '-ffunction-sections', '-fdata-sections', '-include'+str(watch(HOST_CONFIG)), '-DDECLSPEC=']
    common += ['-I'+str(p) for p in includes]
    objects = []
    commands = []
    for source in [oics/p for p in ('ICSChannel.cpp', 'ICSControl.cpp', 'ICSInputControlSystem.cpp',
        'ICSInputControlSystem_keyboard.cpp', 'ICSInputControlSystem_mouse.cpp', 'ICSInputControlSystem_joystick.cpp',
        'tinyxml/tinyxml.cpp', 'tinyxml/tinyxmlparser.cpp', 'tinyxml/tinyxmlerror.cpp', 'tinyxml/tinystr.cpp')]:
        watch(source); obj = out/(source.name+'.o')
        command = common+['-MMD', '-MF', str(obj)+'.d', '-c', str(source), '-o', str(obj)]
        subprocess.run(command, check=True); commands.append(command); objects.append(obj)
        for dep in compiled_dependencies(obj): watch(dep)
        watch(obj); watch(str(obj)+'.d')
    row = next(r for r in manifest['files'] if r['relative'].endswith('/bindingsmanager.cpp'))
    variants = {}
    for platform in ('ps3', 'desktop'):
        for variant in ('control', 'candidate'):
            source = Path(row[variant]).read_text()
            start = source.index('    std::string BindingsManager::getActionControllerBindingName(')
            end = source.index('    const std::initializer_list<int>& BindingsManager::getActionKeySorting()', start)
            body = out/(platform+'-'+variant+'.inc'); body.write_text(source[start:end]); watch(body)
            executable = out/(platform+'-'+variant)
            command = common+(['-D__PSL1GHT__=1'] if platform == 'ps3' else [])+[
                '-DWP1366_SDL_NAMES_BODY="'+str(sdl_body)+'"', '-DWP1366_BINDINGS_BODY="'+str(body)+'"',
                '-MMD', '-MF', str(executable)+'.d', str(harness)]+[str(p) for p in objects]+[
                '-Wl,--gc-sections', '-o', str(executable)]
            subprocess.run(command, check=True); commands.append(command); watch(executable)
            watch(str(executable)+'.d')
            for dep in compiled_dependencies(executable): watch(dep)
            run = subprocess.run([str(executable)], capture_output=True, text=True)
            (out/(executable.name+'.out')).write_text(run.stdout)
            (out/(executable.name+'.err')).write_text(run.stderr)
            print(executable.name+'\n'+run.stdout, end='', flush=True)
            assert not run.stderr and run.returncode in (0,1), run.stderr
            cases = dict((name, passed == '1') for name, passed in re.findall(
                r'WP1366_MOVEMENT_NAME_CASE name=(\S+) passed=([01])', run.stdout))
            assert len(cases) == 18
            variants[executable.name] = dict(exit_code=run.returncode, cases=cases,
                executable_sha256=checked[str(executable)], body_sha256=checked[str(body)])
    expected = {'forward', 'backward', 'left', 'right', 'missing_discrete_channel', 'remapped_axis',
        'inverted_binding', 'inverted_channel', 'negative_weight', 'double_inversion', 'combined_direction_buttons'}
    control_failures = {name for name, passed in variants['ps3-control']['cases'].items() if not passed}
    passed = control_failures == expected and all(variants['ps3-candidate']['cases'].values())
    desktop_unchanged = variants['desktop-control']['cases'] == variants['desktop-candidate']['cases']
    for p, h in checked.items(): assert hashlib.sha256(Path(p).read_bytes()).hexdigest() == h, p
    report = dict(work_package='WP-1366', host_tests_passed=passed and desktop_unchanged,
        real_oics=True, exact_engine_lookup_bodies=True, asan_ubsan=True, desktop_unchanged=desktop_unchanged,
        unused_sdl_keyboard_name_boundary='SDL_GetScancodeName aborts if called; no SDL device backend linked',
        source_manifest=str(manifest_path), source_manifest_sha256=checked[str(manifest_path)],
        variants=variants, expected_control_failures=sorted(expected), commands=commands,
        physical_ps3_evidence=False, runtime_tested=False, checked_files_sha256=checked)
    (out/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    assert report['host_tests_passed']
    print('WP1366_MOVEMENT_NAMES_PASS real_oics=1 cases=18 desktop_unchanged=1 asan_ubsan=1')


if __name__ == '__main__': main()

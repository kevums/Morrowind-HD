#!/usr/bin/env python3
"""Reproduce consumed stick releases in exact routing bodies with real ICS."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from check_movement_prompts_wp1366 import SDL, HOST_CONFIG, MYGUI
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_controller_release_wp1383 import ROOT, SOURCE, BASE_SHA, digest, transform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    out = args.output.resolve(); assert not out.exists(); out.mkdir(parents=True)
    checked = {}
    def watch(path, expected=None):
        p = Path(path).resolve(strict=True); value = digest(p)
        assert expected is None or expected == value, str(p)
        checked[str(p)] = value
        return p
    manifest_path = watch(args.source_root/'source-manifest.json')
    manifest = json.loads(manifest_path.read_bytes())
    assert manifest['work_package'] == 'WP-1383' and manifest['baseline_sha256'] == BASE_SHA
    for role in ('original','control','candidate'): watch(manifest[role], manifest[role+'_sha256'])
    watch(manifest['preparer'], manifest['preparer_sha256'])
    assert transform(Path(manifest['control']).read_text()) == Path(manifest['candidate']).read_text()
    watch(__file__)
    harness = watch(ROOT/'tests/input/controller_release_wp1383.cpp')
    oics = SOURCE/'extern/oics'
    includes = [SOURCE, oics/'include', oics/'include/oics', oics/'tinyxml', SDL/'include', MYGUI]
    common = ['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',
              '-ffunction-sections','-fdata-sections','-include'+str(watch(HOST_CONFIG)),'-DDECLSPEC=']
    common += ['-I'+str(p) for p in includes]
    commands = []; objects = []
    for relative in ('ICSChannel.cpp','ICSControl.cpp','ICSInputControlSystem.cpp',
            'ICSInputControlSystem_keyboard.cpp','ICSInputControlSystem_mouse.cpp','ICSInputControlSystem_joystick.cpp',
            'tinyxml/tinyxml.cpp','tinyxml/tinyxmlparser.cpp','tinyxml/tinyxmlerror.cpp','tinyxml/tinystr.cpp'):
        source = watch(oics/relative); obj = out/(source.name+'.o')
        command = common+['-MMD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
        subprocess.run(command, check=True); commands.append(command); objects.append(obj)
        for dep in compiled_dependencies(obj): watch(dep)
        watch(obj); watch(str(obj)+'.d')
    variants = {}
    for variant in ('control','candidate'):
        source = Path(manifest[variant]).read_text()
        sections = {}
        for name, start, end in (
            ('AXIS','    void ControllerManager::axisMoved(', '    void ControllerManager::controllerAdded('),
            ('GUI','    bool ControllerManager::gamepadToGuiControl(const SDL_ControllerAxisEvent&', '    float ControllerManager::getAxisValue(')):
            a = source.index(start); b = source.index(end,a)
            path = out/(variant+'-'+name+'.inc'); path.write_bytes(source[a:b].encode()); watch(path)
            sections[name] = path
        for platform in ('ps3','desktop'):
            exe = out/(platform+'-'+variant)
            command = common+(['-D__PSL1GHT__=1'] if platform=='ps3' else [])
            command += ['-DWP1383_'+key+'_BODY="'+str(value)+'"' for key,value in sections.items()]
            command += ['-MMD','-MF',str(exe)+'.d',str(harness)]+[str(o) for o in objects]+['-Wl,--gc-sections','-o',str(exe)]
            subprocess.run(command, check=True); commands.append(command); watch(exe); watch(str(exe)+'.d')
            for dep in compiled_dependencies(exe): watch(dep)
            run = subprocess.run([str(exe)],capture_output=True,text=True)
            for suffix,text in (('.out',run.stdout),('.err',run.stderr)):
                p = Path(str(exe)+suffix); p.write_bytes(text.encode()); watch(p)
            print(exe.name+'\n'+run.stdout, end='', flush=True)
            assert run.returncode in (0,1) and not run.stderr, run.stderr
            cases = {name: result=='1' for name,result in re.findall(r'WP1383_CASE name=(\S+) passed=([01])',run.stdout)}
            assert len(cases)==25
            variants[exe.name] = dict(cases=cases,exit_code=run.returncode,executable_sha256=digest(exe))
    expected = {f'modal_release_{i}' for i in range(4)} | {
        'consumed_nonzero','disabled_nonzero','disabled_release','controller_disabled_release','near_zero_modal_release'}
    failures = {k for k,v in variants['ps3-control']['cases'].items() if not v}
    assert failures == expected, failures
    assert all(variants['ps3-candidate']['cases'].values())
    assert variants['desktop-control']['cases'] == variants['desktop-candidate']['cases']
    for p,h in checked.items(): assert digest(p)==h,p
    report = dict(work_package='WP-1383',host_tests_passed=True,real_ics=True,actual_axis_and_gui_routing_bodies=True,
        asan_ubsan_passed=True,desktop_unchanged=True,expected_control_failures=sorted(expected),
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),variants=variants,
        commands=commands,checked_files_sha256=checked,
        boundaries='Synthetic settings, window flags and bindings wrapper; actual routing bodies and ICS state. Rebinding delegation tested, not device rebinding. No SDL device backend or rendered MyGUI widget.',
        native_control_reproduced=False,native_runtime_tested=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False)
    (out/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1383_HOST_PASS cases=25 reproduced_failures=9 real_ics=1 desktop_unchanged=1 asan_ubsan=1')


if __name__ == '__main__': main()

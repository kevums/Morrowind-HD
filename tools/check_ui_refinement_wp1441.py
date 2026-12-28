"""Run host geometry and actual OSG cursor decoder checks with sanitizers."""
import json
import shlex
import subprocess
from pathlib import Path
from build_ui_streaming_hardware_wp1440 import ROOT, ART, digest

def main():
    out = ART / 'wp1441-ui-refinement-host-v1'
    out.mkdir(exist_ok=True)
    build = Path('/home/kevums/.cache/openmw-ps3/wp1301-host-tests')
    commands = [shlex.split(c) for c in subprocess.check_output(
        ['ninja', '-t', 'commands', 'osg_resource_lowering_test'], cwd=build, text=True).splitlines()]
    original = next(c for c in commands if c[-1].endswith('/test_osg_resource_lowering.cpp'))
    includes = []
    for i, flag in enumerate(original):
        if flag == '-isystem': includes += [flag, original[i+1]]
    link = next(c for c in commands if '-o' in c and c[c.index('-o')+1] == 'tests/renderer/osg_resource_lowering_test')
    libraries = link[link.index('-o')+2:-2]
    common = ['g++', '-std=c++20', '-g', '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I', str(ROOT)]
    sources = ['tests/renderer/test_mainmenu_model_wp1438.cpp', 'tests/renderer/test_cursor_decode_wp1441.cpp']
    for source, name in zip(sources, ['menu', 'cursor']):
        binary = out / name
        command = common + includes + [str(ROOT/source)]
        if name == 'cursor':
            command += [str(ROOT/'platform/ps3/osg/OsgResourceLowering.cpp')] + libraries
        command += ['-o', str(binary)]
        subprocess.run(command, check=True)
        subprocess.run([str(binary)], check=True)
        print(name, 'PASS', flush=True)
    watched = sources + ['platform/ps3/ui/MainMenuModel.hpp', 'platform/ps3/osg/OsgCursorImage.hpp',
        'platform/ps3/osg/OsgResourceLowering.cpp', 'platform/ps3/renderer/NativeUiCursorImage.hpp',
        'overlays/openmw-0.51.0/wp1441-cursor-decoding.patch']
    result = dict(passed=True, asan_ubsan=True, menu_below_logo=True, rgba_and_bc1_cursor_colors=True,
        source_sha256={p:digest(ROOT/p) for p in watched}, rpcs3_run=False, hardware_tested=False)
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__ == '__main__': main()

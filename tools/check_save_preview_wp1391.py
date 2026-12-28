"""Exercise bounded preview pixels and actual libjpeg under ASan/UBSan."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import re
from prepare_save_preview_wp1391 import CAPTURE, transform
from control_additive_fog_units_wp1319 import sdk_environment

ROOT = Path(__file__).resolve().parents[1]


def fixtures(output):
    from PIL import Image
    specs = {'native': (518,266), 'legacy':(1280,658), 'hd':(1920,1080),
        'square':(4096,4096), 'tiny':(4,4), 'too-wide':(4097,266),
        'too-tall':(518,4097)}
    for name, size in specs.items():
        image = Image.new('RGB',size,(255,0,0))
        image.paste((0,0,255),(0,size[1]//2,size[0],size[1]))
        image.save(output/(name+'.jpg'), quality=95)
    Image.new('RGB',(1280,658)).save(output/'black-legacy.jpg',quality=100)
    Image.new('RGB',(1280,658)).save(output/'progressive.jpg',progressive=True)
    Image.new('L',(1280,658),128).save(output/'gray.jpg')
    Image.new('CMYK',(1280,658)).save(output/'cmyk.jpg')


def main():
    output = ROOT/'artifacts/diagnostics/wp1391-save-preview-host-v1'
    output.mkdir(parents=True, exist_ok=True)
    if '--fixtures-only' in sys.argv:
        fixtures(output)
        return
    source = ROOT/'tests/renderer/test_save_preview_wp1391.cpp'
    executable = output/'save-preview-test'
    command = ['g++','-std=c++20','-g','-O1','-Wall','-Wextra','-Werror',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(ROOT),
        str(source),'-ljpeg','-o',str(executable)]
    subprocess.run(command,check=True)
    run = subprocess.run([str(executable),str(output)],check=True,text=True,capture_output=True)
    print(run.stdout, end='')
    assert not run.stderr
    manifest_path = ROOT/'artifacts/diagnostics/wp1391-save-preview-source-v1/source-manifest.json'
    manifest = json.loads(manifest_path.read_bytes())
    inputs = [source,Path(__file__).resolve(),ROOT/'platform/ps3/renderer/SavePreview.hpp',
        ROOT/'platform/ps3/renderer/SavePreviewMemory.hpp',ROOT/'platform/ps3/osg/SavePreviewJpeg.hpp']
    for row in manifest['files']:
        before,after = Path(row['control']),Path(row['candidate'])
        assert hashlib.sha256(before.read_bytes()).hexdigest() == row['control_sha256']
        assert hashlib.sha256(after.read_bytes()).hexdigest() == row['candidate_sha256']
        assert transform(row['relative'],before.read_text()) == after.read_text()
        inputs += [before,after]
    desktop_equal = []
    for row in manifest['files']:
        if row['relative'].startswith('apps/'):
            variants = []
            for role in ('control','candidate'):
                text = Path(row[role]).read_text()
                text = re.sub(r'^\s*#\s*include[^\n]*$', '', text, flags=re.M)
                preprocessed = subprocess.run(['g++','-E','-P','-x','c++','-'],
                    input=text,text=True,capture_output=True,check=True)
                variants.append(preprocessed.stdout)
            assert variants[0] == variants[1], row['relative']
            desktop_equal.append(row['relative'])
    rsx = next(Path(row['candidate']) for row in manifest['files'] if row['relative'].endswith('RsxRenderDevice.cpp'))
    assert rsx.read_text().count(CAPTURE) == 1
    capture_body = output/'capture.inc'; capture_body.write_text(CAPTURE)
    capture_source = ROOT/'tests/renderer/save_preview_capture_wp1391.cpp'
    capture_exe = output/'capture-test'
    capture_command = ['g++','-std=c++20','-g','-O1','-Wall','-Wextra','-Werror',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(ROOT),
        '-DWP1391_CAPTURE_BODY="'+str(capture_body)+'"',str(capture_source),'-o',str(capture_exe)]
    subprocess.run(capture_command,check=True)
    capture_run = subprocess.run([str(capture_exe)],check=True,text=True,capture_output=True)
    assert not capture_run.stderr
    print(capture_run.stdout,end='')
    dialog = next(Path(row['candidate']) for row in manifest['files'] if row['relative'].endswith('savegamedialog.cpp'))
    text = dialog.read_text()
    start = text.index('        // Reset the image for the case')
    end = text.index('    ControllerButtons* SaveGameDialog::getControllerButtons()',start)
    dialog_body = output/'dialog.inc'; dialog_body.write_text(text[start:end])
    dialog_source = ROOT/'tests/renderer/save_preview_dialog_wp1391.cpp'
    dialog_exe = output/'dialog-test'
    dialog_command = ['g++','-std=c++20','-g','-O1','-Wall','-Wextra','-Werror',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-I'+str(ROOT),
        '-DWP1391_DIALOG_BODY="'+str(dialog_body)+'"',str(dialog_source),'-ljpeg','-o',str(dialog_exe)]
    subprocess.run(dialog_command,check=True)
    dialog_run = subprocess.run([str(dialog_exe),str(output/'legacy.jpg')],check=True,text=True,capture_output=True)
    assert not dialog_run.stderr
    print(dialog_run.stdout,end='')
    native_source = output/'headers.cpp'
    native_source.write_text('#include "platform/ps3/osg/SavePreviewJpeg.hpp"\n'
        '#include "platform/ps3/renderer/SavePreviewMemory.hpp"\n'
        'bool previewProbe(std::span<const char> jpeg, std::span<unsigned char> rgb) {\n'
        ' return OpenMWPS3::Renderer::canAllocateSavePreview("probe", 1048576)\n'
        ' && OpenMWPS3::OSG::decodeSavePreviewJpeg(jpeg,rgb); }\n')
    sdk = Path('/home/kevums/.local/ps3dev-gcc13-da9c7f75')
    native_command = [str(sdk/'ppu/bin/ppu-g++'),'-std=c++20','-O2','-Wall','-Wextra','-Werror',
        '-D__PSL1GHT__=1','-I'+str(ROOT),'-I'+str(sdk/'ppu/include'),
        '-I'+str(sdk/'portlibs/ppu/include'),'-c',str(native_source),'-o',str(output/'headers.ppu.o')]
    subprocess.run(native_command,env=sdk_environment(native_command),check=True)
    inputs += [manifest_path,capture_source,capture_body,dialog_source,dialog_body,native_source,
        ROOT/'tools/prepare_save_preview_wp1391.py']
    inputs += sorted(output.glob('*.jpg')) + [executable,capture_exe,dialog_exe,output/'headers.ppu.o']
    report = dict(work_package='WP-1391',helper_tests_passed=True,asan_ubsan_passed=True,
        actual_capture_body_tested=True,actual_dialog_body_tested=True,native_headers_compiled=True,
        desktop_preprocessed_engine_sources_unchanged=desktop_equal,
        desktop_check_scope='Include directives removed; non-PS3 preprocessed source equality, not a desktop build.',
        native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False,
        compiler_commands=[command,capture_command,dialog_command,native_command],
        output=run.stdout+capture_run.stdout+dialog_run.stdout,
        checked_files_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs})
    (ROOT/'reports/input/wp1391-save-preview-host-v1.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    main()

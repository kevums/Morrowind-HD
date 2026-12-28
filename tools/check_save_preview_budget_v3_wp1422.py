"""Exercise exact preview source against real JPEG with ASan/UBSan."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from prepare_save_preview_budget_v3_wp1422 import ROOT, OUT as SOURCE, HEADER, HELPER, DIALOG, digest, transform
from control_additive_fog_units_wp1319 import sdk_environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, default=3)
    args = parser.parse_args()
    out = ROOT/f'artifacts/diagnostics/wp1422-save-preview-budget-host-v{args.attempt}'
    assert not out.exists(); out.mkdir(parents=True)
    (out/'used-checker.py').write_bytes(Path(__file__).read_bytes())
    checked = {}
    def watch(path, expected=None):
        path = Path(path).resolve(strict=True); h = digest(path)
        assert expected is None or h == expected, str(path)
        checked[str(path)] = h; return path
    manifest = watch(SOURCE/'source-manifest.json')
    m = json.loads(manifest.read_bytes())
    watch(m['preparer'], m['preparer_sha256'])
    rows = {row['relative']: row for row in m['files']}
    for row in m['files']:
        for role in ('control', 'candidate'): watch(row[role], row[role+'_sha256'])
        if row['relative'] != HELPER:
            assert transform(row['relative'], Path(row['control']).read_text()) == Path(row['candidate']).read_text()
    fixtures = ROOT/'artifacts/diagnostics/wp1391-save-preview-host-v1'
    actual = watch(ROOT/'reports/runtime/wp1419-intro-route-0001/save-preview-1.jpg',
        'af8d51d4f1546024e4ed071386d50c1b9b6d700fb5670aaad299d3b93a6cb14d')
    positive = [watch(fixtures/(n+'.jpg')) for n in ('native', 'legacy', 'hd', 'square', 'tiny', 'gray', 'black-legacy')]+[actual]
    for p in fixtures.glob('*.jpg'): watch(p)
    allocations_source = watch(ROOT/'tests/renderer/save_preview_lifetime_wp1398.cpp').read_text()
    allocations = out/'allocations.inc'
    allocations.write_text(allocations_source[allocations_source.index('namespace Allocations'):allocations_source.index('namespace Model')])
    watch(allocations)
    library = watch(Path(subprocess.check_output(['g++', '-print-file-name=libjpeg.a'], text=True).strip()))
    test = watch(ROOT/'tests/renderer/save_preview_budget_wp1422.cpp')
    old_test = watch(ROOT/'tests/renderer/test_save_preview_wp1391.cpp')
    old_dialog = watch(ROOT/'tests/renderer/save_preview_dialog_wp1391.cpp')
    commands, runs = [], []
    def run(command):
        commands.append(list(map(str, command)))
        result = subprocess.run(command, text=True, capture_output=True)
        runs.append(dict(command=list(map(str, command)), exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (out/'runs.json').write_text(json.dumps(runs, indent=2)+'\n')
        assert result.returncode == 0 and not result.stderr, runs[-1]
        print(result.stdout, end='', flush=True)
        return result.stdout
    desktop = []
    for role in ('control', 'candidate'):
        tree = out/role; tree.mkdir()
        for relative in (HEADER, HELPER):
            if role == 'control' and relative == HELPER: continue
            target = tree/relative; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(Path(rows[relative][role]).read_bytes()); watch(target)
        for name in ('SavePreview.hpp', 'SavePreviewMemory.hpp'):
            target = tree/'platform/ps3/renderer'/name; target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(watch(ROOT/'platform/ps3/renderer'/name).read_bytes()); watch(target)
        common = ['g++', '-std=c++20', '-g', '-O1', '-Wall', '-Wextra', '-Werror',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-I'+str(tree), '-I'+str(ROOT)]
        regression = tree/'regression'
        run(common+[str(old_test), str(library), '-o', str(regression)])
        run([str(regression), str(fixtures)])
        binary = tree/'decoder'
        run(common+['-DWP1422_CANDIDATE='+str(int(role == 'candidate')),
            '-DWP1422_ALLOCATIONS="'+str(allocations)+'"', str(test), str(library),
            '-Wl,--wrap=malloc,--wrap=free,--wrap=calloc,--wrap=realloc', '-o', str(binary)])
        for fixture in positive:
            run([str(binary), str(fixture), str(tree/(fixture.name+'.rgb')), fixture.name])
        text = Path(rows[DIALOG][role]).read_text()
        body = text[text.index('        // Reset the image for the case'):text.index('    ControllerButtons* SaveGameDialog::getControllerButtons()')]
        body_path = tree/'dialog.inc'; body_path.write_text(body); watch(body_path)
        dialog = tree/'dialog'
        run(common+['-DWP1391_DIALOG_BODY="'+str(body_path)+'"', str(old_dialog), str(library), '-o', str(dialog)])
        run([str(dialog), str(actual)])
        stripped = re.sub(r'^\s*#\s*include[^\n]*$', '', text, flags=re.M)
        desktop.append(subprocess.run(['g++', '-E', '-P', '-x', 'c++', '-'], input=stripped,
            text=True, capture_output=True, check=True).stdout)
    assert desktop[0] == desktop[1]
    for fixture in positive:
        assert (out/'control'/(fixture.name+'.rgb')).read_bytes() == (out/'candidate'/(fixture.name+'.rgb')).read_bytes()
    # Native headers and manager callbacks must compile against the shipped ABI.
    native = out/'headers.cpp'
    native.write_text('#include "platform/ps3/osg/SavePreviewJpeg.hpp"\n'
        'bool probe(std::span<const char> j, std::span<unsigned char> p) {\n'
        'return OpenMWPS3::OSG::decodeSavePreviewJpeg(j,p); }\n')
    sdk = Path('/home/kevums/.local/ps3dev-gcc13-wp1064-os')
    native_command = [str(sdk/'ppu/bin/ppu-g++'), '-std=c++20', '-Os', '-Wall', '-Wextra', '-Werror',
        '-D__PSL1GHT__=1', '-I'+str(out/'candidate'), '-I'+str(ROOT), '-I'+str(sdk/'ppu/include'),
        '-I'+str(sdk/'portlibs/ppu/include'), '-c', str(native), '-o', str(out/'headers.ppu.o')]
    result = subprocess.run(native_command, env=sdk_environment(native_command), text=True, capture_output=True)
    runs.append(dict(command=native_command, exit_code=result.returncode, stdout=result.stdout, stderr=result.stderr))
    (out/'runs.json').write_text(json.dumps(runs, indent=2)+'\n')
    assert result.returncode == 0 and not result.stderr, runs[-1]
    watch(native); watch(out/'headers.ppu.o'); watch(__file__)
    report = dict(work_package='WP-1422', source_manifest=str(manifest), source_manifest_sha256=digest(manifest),
        host_tests_passed=True, asan_ubsan=True, actual_decoder=True, real_static_jpeg=True,
        actual_dialog_body=True, dialog_osg_and_kernel_modeled=True,
        pixel_identical_positive_fixtures=len(positive), exact_observed_save_decoded=True,
        arena_exhaustion_and_recovery_tested=True, desktop_preprocessed_tokens_unchanged=True,
        native_headers_compiled=True, full_native_object_compiled=False, runtime_tested=False,
        reserve_lowered=False, physical_ps3_tested=False, checked_files_sha256=checked, runs=runs)
    (out/'result.json').write_text(json.dumps(report, indent=2)+'\n')
    print('WP1422_HOST_PASS pixels_exact=8 reserve_unchanged=1 native_headers=1')


if __name__ == '__main__': main()

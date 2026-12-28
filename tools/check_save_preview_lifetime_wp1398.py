"""Compare actual retained/candidate bodies with the real OSG JPEG writer."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from check_map_save_memory_wp1395 import local_path, OSG
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_save_preview_lifetime_wp1398 import ROOT, OUT as SOURCE, transform, digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--attempt', type=int, default=1)
    args = parser.parse_args()
    out = ROOT/f'artifacts/diagnostics/wp1398-save-preview-lifetime-host-v{args.attempt}'
    assert not out.exists()
    out.mkdir(parents=True)
    checked = {}
    def watch(p, expected=None):
        p = local_path(str(p)).resolve(strict=True)
        h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p
    manifest_path = watch(SOURCE/'source-manifest.json')
    manifest = json.loads(manifest_path.read_bytes())
    sources = {}
    for row in manifest['files']:
        texts = {role: watch(row[role], row[role+'_sha256']).read_text() for role in ('control','candidate')}
        assert transform(row['relative'], texts['control']) == texts['candidate']
        sources[row['relative']] = texts
    rsx = sources['platform/ps3/rsx/RsxRenderDevice.cpp']
    state = sources['apps/openmw/mwstate/statemanagerimp.cpp']
    desktop = []
    for role in ('control','candidate'):
        stripped = re.sub(r'^\s*#\s*include[^\n]*$', '', state[role], flags=re.M)
        desktop.append(subprocess.run(['g++','-E','-P','-x','c++','-'], input=stripped,
            text=True,capture_output=True,check=True).stdout)
    assert desktop[0] == desktop[1]
    source = watch(ROOT/'tests/renderer/save_preview_lifetime_wp1398.cpp')
    (out/'used-test-source.cpp').write_bytes(source.read_bytes())
    (out/'used-checker.py').write_bytes(Path(__file__).read_bytes())
    libs = [watch(OSG/'build-host/lib'/('lib'+name+'.a')) for name in ('osgdb_jpeg','osgDB','osg','OpenThreads')]
    libs += [watch('/usr/lib/x86_64-linux-gnu/libjpeg.a')]
    jpeg_writer = watch(next((OSG/'source').glob('*/src/osgPlugins/jpeg/ReaderWriterJPEG.cpp')))
    assert 'new osg::Image(img)' in jpeg_writer.read_text()
    flags = ['-std=c++20','-O1','-g','-Wall','-Wextra','-Werror',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie',
        '-I'+str(ROOT),'-isystem',str(OSG/'build-host/include'),'-isystem',
        str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include')]
    runs = []
    for role in ('control','candidate'):
        directory = out/role; directory.mkdir()
        capture = rsx[role][rsx[role].index('    bool RsxRenderDevice::captureSavePreview('):
            rsx[role].index('    bool RsxRenderDevice::initializeReadback(bool bounded)')]
        write = state[role][state[role].index('void MWState::StateManager::writeScreenshot('):]
        defines = []
        for name, body in (('CAPTURE',capture),('WRITE',write)):
            p = directory/(name.lower()+'.inc'); p.write_bytes(body.encode()); watch(p)
            defines.append('-DWP1398_'+name+'_BODY="'+str(p)+'"')
        obj = directory/'test.o'
        compile_command = ['g++',*flags,*defines,'-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
        subprocess.run(compile_command,check=True)
        executable = directory/'test'
        link_command = ['g++','-fsanitize=address,undefined','-no-pie',str(obj),*map(str,libs),
            '-Wl,--wrap=malloc,--wrap=free,--wrap=calloc,--wrap=realloc',
            '-lGL','-pthread','-ldl','-o',str(executable)]
        subprocess.run(link_command,check=True)
        run = subprocess.run([str(executable),role,str(directory/'preview.jpg')],capture_output=True,text=True)
        (directory/'stdout.txt').write_text(run.stdout); (directory/'stderr.txt').write_text(run.stderr)
        assert run.returncode == 0 and not run.stderr, (run.returncode,run.stdout,run.stderr)
        assert 'WP1398_LIFETIME_HOST_PASS variant='+role in run.stdout
        print(run.stdout,end='',flush=True)
        for p in compiled_dependencies(obj): watch(p)
        for p in directory.iterdir(): watch(p)
        runs.append(dict(role=role,compile_command=compile_command,link_command=link_command,stdout=run.stdout))
    assert (out/'candidate/preview.jpg').is_file()
    assert (out/'candidate/preview.jpg.noise.jpg').stat().st_size > 50000
    watch(__file__); watch(ROOT/'tools/prepare_save_preview_lifetime_wp1398.py')
    result = dict(work_package='WP-1398',source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        host_tests_passed=True,asan_ubsan=True,actual_capture_and_write_bodies_tested=True,
        real_osg_jpeg_writer=True,modeled_kernel_gpu_and_screenshot_dispatch=True,
        candidate_capture_without_existing_tile=True,control_reproduces_observed_rejection=True,
        reserve_bytes=8388608,encode_allowance_bytes=2097152,
        desktop_preprocessed_tokens_unchanged=True,
        allocation_measurement='C++ new/delete plus static OSG/JPEG malloc/calloc/realloc/free requests during encoding; excludes shared-library internal allocations and allocator overhead. Host sizes, not a PS3 peak guarantee.',
        native_game_compiled=False,runtime_tested=False,hardware_freeze_resolved=False,
        compiler_runs=runs,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1398_HOST_VERIFIED inputs='+str(len(checked)),flush=True)


if __name__ == '__main__': main()

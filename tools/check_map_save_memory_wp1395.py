"""Host control/candidate comparison of native map-save bodies and real PNGs."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_map_save_memory_wp1395 import transform

ROOT = Path(__file__).resolve().parents[1]
OSG = Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')
SOURCE = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-source-v1'
OUT = ROOT/'artifacts/diagnostics/wp1395-map-save-memory-host-v1'


def local_path(value):
    return ROOT/value.replace('\\','/').split('/openmw-ps3/',1)[1] if ':' in value else Path(value)


def main():
    checked = {}

    def watch(path, expected=None):
        path = local_path(str(path)).resolve(strict=True)
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert expected is None or digest == expected, str(path)
        checked[str(path)] = digest
        return raw

    assert not OUT.exists()
    OUT.mkdir(parents=True)
    manifest = json.loads(watch(SOURCE/'source-manifest.json'))
    assert manifest['work_package'] == 'WP-1395' and len(manifest['files']) == 1
    row = manifest['files'][0]
    before, after = [watch(row[role], row[role+'_sha256']).decode() for role in ('control','candidate')]
    assert transform(before) == after
    fixture_review = json.loads(watch(ROOT/'reports/input/wp1395-map-loss-review-v1.json'))
    assert fixture_review['explored_map_pixels_lost_on_low_memory_reload']
    for path, digest in fixture_review['checked_files_sha256'].items(): watch(path,digest)
    fixture = ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map-bottom-up.rgba'
    source = ROOT/'tests/renderer/map_save_memory_wp1395.cpp'
    watch(source)
    flags = ['-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-D__PSL1GHT__=1',
        '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie',
        '-I'+str(ROOT),'-isystem',str(OSG/'build-host/include'),'-isystem',
        str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include')]
    libraries = [OSG/'build-host/lib'/('lib'+name+'.a') for name in ('osgdb_png','osgDB','osg','OpenThreads')]
    for path in libraries: watch(path)
    reports, desktop = [], []
    for role, text in (('control',before),('candidate',after)):
        directory = OUT/role
        directory.mkdir()
        sections = dict(
            PNG=text[text.index('    std::vector<char> writePng('):text.index('\n}\n\nnamespace MWRender')],
            WORK=text[text.index('    struct GlobalMap::WritePng'):text.index('\n    GlobalMap::GlobalMap(')],
            PREPARE=text[text.index('    void GlobalMap::asyncWritePng()'):text.rindex('\n}')],
            WRITE=text[text.index('    void GlobalMap::write('):text.index('\n    struct Box')])
        includes = []
        for name, body in sections.items():
            path=directory/(name.lower()+'.inc')
            path.write_bytes(body.encode())
            watch(path)
            includes.append('-DWP1395_'+name+'_BODY="'+str(path)+'"')
        obj=directory/'test.o'
        command=['g++',*flags,*includes,'-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
        subprocess.run(command,check=True)
        executable=directory/'test'
        link=['g++','-fsanitize=address,undefined','-no-pie',str(obj),*map(str,libraries),
            '-lpng','-lz','-lGL','-pthread','-ldl','-o',str(executable)]
        subprocess.run(link,check=True)
        run=subprocess.run([str(executable),role,str(fixture),str(directory)],text=True,capture_output=True)
        (directory/'stdout.txt').write_text(run.stdout)
        (directory/'stderr.txt').write_text(run.stderr)
        assert run.returncode == 0, (role,run.returncode,run.stdout,run.stderr)
        assert not run.stderr and 'WP1395_MAP_SAVE_HOST_PASS variant='+role in run.stdout
        assert 'prepare_full_image_arrays='+('0' if role=='candidate' else '5') in run.stdout
        print(run.stdout,end='',flush=True)
        for path in compiled_dependencies(obj): watch(path)
        for path in directory.iterdir(): watch(path)
        reports.append(dict(variant=role,compile_command=command,link_command=link,output=run.stdout))
        # Includes stripped: prove unchanged non-PS3 source, not a desktop build.
        stripped=re.sub(r'^\s*#\s*include[^\n]*$','',text,flags=re.M)
        desktop.append(subprocess.run(['g++','-E','-P','-x','c++','-'],input=stripped,
            text=True,capture_output=True,check=True).stdout)
    assert desktop[0] == desktop[1]
    watch(__file__)
    watch(ROOT/'tools/prepare_map_save_memory_wp1395.py')
    result=dict(work_package='WP-1395',host_tests_passed=True,asan_ubsan=True,
        actual_save_method_bodies_tested=True,real_osg_image_and_png=True,
        publication_scheduler_and_work_queue_modeled=True,
        control_full_image_clone_bytes_per_preparation=954*864*4,
        candidate_full_image_clones_per_preparation=0,
        desktop_preprocessed_source_unchanged=True,compiler_runs=reports,
        native_game_compiled=False,runtime_tested=False,low_memory_map_restore_fixed=False,
        checked_files_sha256=checked)
    (OUT/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1395_MAP_SAVE_HOST_VERIFIED files='+str(len(checked)),flush=True)


if __name__ == '__main__':
    main()

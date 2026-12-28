"""Test extracted map restore and record-dispatch bodies with real PNG storage."""
import json
from pathlib import Path
import re
import subprocess

from check_map_save_memory_wp1395 import OSG, local_path
from compile_native_world_unit_wp1317 import compiled_dependencies
from prepare_map_save_memory_wp1395 import ROOT, digest

SOURCE = ROOT/'artifacts/diagnostics/wp1396-map-restore-source-v3'
OUT = ROOT/'artifacts/diagnostics/wp1396-map-restore-host-v5'


def main():
    assert not OUT.exists()
    OUT.mkdir(parents=True)
    checked = {}
    def watch(p, expected=None):
        p = local_path(str(p)).resolve(strict=True)
        h = digest(p)
        assert expected is None or h == expected, str(p)
        checked[str(p)] = h
        return p
    m = json.loads(watch(SOURCE/'source-manifest.json').read_bytes())
    watch(m['helper'], m['helper_sha256'])
    watch(m['root_helper'], m['helper_sha256'])
    source = watch(ROOT/'tests/renderer/map_restore_wp1396.cpp')
    fixture = watch(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map.png',
        '5636bb16b2295c5fe8f4bbe4db473367840186edf0b2adbf058b6d68f8933473')
    expected = watch(ROOT/'artifacts/diagnostics/wp1395-map-save-fixtures-v1/interior-map-bottom-up.rgba',
        '30fc0dacc448575155473d2240ccbefe6ca231482e744e8e9ade6589a48235d2')
    libraries = [OSG/'build-host/lib'/('lib'+name+'.a') for name in ('osgdb_png','osgDB','osg','OpenThreads')]
    for p in libraries:
        watch(p)
    reports = []
    desktop = {}
    for role in ('control','candidate'):
        files = {r['relative']:watch(r[role],r[role+'_sha256']).read_text() for r in m['files']}
        render = files['apps/openmw/mwrender/globalmap.cpp']
        window = files['apps/openmw/mwgui/mapwindow.cpp']
        policy = window if role == 'control' else render
        policy = policy[policy.index('    bool should'):policy.index('\n#endif',policy.index('    bool should'))]
        bodies = dict(POLICY=policy, READ=render[render.index('    struct Box'):render.index('    osg::ref_ptr<osg::Texture2D> GlobalMap::getBaseTexture')],
            WINDOW=window[window.index('    void MapWindow::readRecord'):window.index('    void MapWindow::setAlpha')])
        directory = OUT/role
        directory.mkdir()
        includes = []
        for name,text in bodies.items():
            p = directory/(name.lower()+'.inc')
            p.write_bytes(text.encode())
            includes.append('-DWP1396_'+name+'_BODY="'+str(p)+'"')
        obj = directory/'test.o'
        command = ['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-D__PSL1GHT__=1',
            '-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie',
            '-I'+str(ROOT),'-isystem',str(OSG/'build-host/include'),'-isystem',
            str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include'),
            *includes,'-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)]
        subprocess.run(command,check=True)
        exe = directory/'test'
        link = ['g++','-fsanitize=address,undefined','-no-pie',str(obj),*map(str,libraries),
            '-lpng','-lz','-lGL','-pthread','-ldl','-o',str(exe)]
        subprocess.run(link,check=True)
        run = subprocess.run([str(exe),role,str(fixture),str(expected)],text=True,capture_output=True)
        (directory/'stdout.txt').write_text(run.stdout)
        (directory/'stderr.txt').write_text(run.stderr)
        assert run.returncode == 0 and not run.stderr, (role,run.returncode,run.stdout,run.stderr)
        assert 'WP1396_MAP_RESTORE_BODY_PASS variant='+role in run.stdout
        print(run.stdout,end='',flush=True)
        for p in compiled_dependencies(obj):
            watch(p)
        for p in directory.iterdir():
            watch(p)
        reports.append(dict(variant=role, compile_command=command, link_command=link, output=run.stdout))
        for relative,text in files.items():
            stripped=re.sub(r'^\s*#\s*include[^\n]*$','',text,flags=re.M)
            result=subprocess.run(['g++','-E','-P','-x','c++','-'],input=stripped,text=True,capture_output=True,check=True).stdout
            # Ignore whitespace-only movement of removed PS3 sections.
            tokens=result.split()
            if role=='control': desktop[relative]=tokens
            else: assert desktop[relative]==tokens, relative
    watch(__file__)
    for role in ('preparer','patch'):
        watch(m[role],m[role+'_sha256'])
    report=dict(work_package='WP-1396',host_tests_passed=True,asan_ubsan=True,
        actual_globalmap_read_body=True,actual_mapwindow_read_record_body=True,
        real_osg_and_png=True,kernel_query_gui_environment_and_publication_modeled=True,
        desktop_preprocessed_tokens_unchanged=True,control_map_loss_reproduced=True,
        candidate_matching_map_restored=True,changed_bounds_low_memory_load_rejected=True,
        changed_bounds_high_memory_resampling_reached=True,compiler_runs=reports,
        source_manifest=str(SOURCE/'source-manifest.json'),source_manifest_sha256=digest(SOURCE/'source-manifest.json'),
        native_candidate_compiled=False,runtime_tested=False,checked_files_sha256=checked)
    (OUT/'result.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print('WP1396_HOST_VERIFIED files='+str(len(checked)),flush=True)


if __name__ == '__main__':
    main()

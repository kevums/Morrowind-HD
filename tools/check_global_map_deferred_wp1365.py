#!/usr/bin/env python3
"""Test deferred publication with actual capture callbacks in an isolated header tree."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from compile_native_world_unit_wp1317 import compiled_dependencies

ROOT=Path(__file__).resolve().parents[1]
OSG=Path('/home/kevums/.cache/openmw-ps3/wp430-final/osg')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--output-root',type=Path,required=True)
    args=parser.parse_args()
    out=args.output_root.resolve();assert not out.exists()
    checked={}
    def read(p,expected=None):
        p=Path(p).resolve(strict=True);data=p.read_bytes();h=hashlib.sha256(data).hexdigest()
        assert expected is None or h==expected,str(p)
        checked[str(p)]=h;return data
    previous=ROOT/'artifacts/diagnostics/wp1364-local-map-host-v2'
    host=json.loads(read(previous/'result.json'));assert host['host_tests_passed'] and host['asan_ubsan']
    for p,h in host['checked_files_sha256'].items():read(p,h)
    manifest=json.loads(read(args.source_root/'source-manifest.json'));assert manifest['work_package']=='WP-1365'
    out.mkdir(parents=True);shadow=out/'include'
    for p in host['checked_files_sha256']:
        p=Path(p)
        if p.is_relative_to(ROOT) and p.suffix in ('.h','.hpp'):
            dest=shadow/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(read(p))
    for row in manifest['files']:
        if row['relative'].startswith('platform/'):
            dest=shadow/row['relative'];dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(read(row['candidate'],row['candidate_sha256']))
    for original,row in manifest['helpers'].items():
        read(original,row['sha256']);dest=shadow/Path(original).relative_to(ROOT)
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(read(row['candidate'],row['sha256']))
    for name in ('OsgGlobalMapPublication.hpp','OsgGlobalMapImage.hpp','OsgRgbaImageCopy.hpp'):
        relative=Path('platform/ps3/osg')/name
        (shadow/relative).write_bytes(read(ROOT/relative))
    flags=['-std=c++20','-O1','-g','-Wall','-Wextra','-Wpedantic','-Werror',
        '-ffunction-sections','-fdata-sections','-fsanitize=address,undefined','-fno-omit-frame-pointer',
        '-I'+str(shadow),'-I'+str(ROOT),'-isystem','/home/kevums/.cache/openmw-ps3/wp440-script-clean/prefix-ppu/include/MYGUI',
        '-isystem',str(OSG/'build-host/include'),'-isystem',
        str(OSG/'source/OpenSceneGraph-a827840baf0786d72e11ac16d5338a4ee25779db/include')]
    for name in ('global_map_deferred_wp1365','local_map_capture_wp1364'):
        source=ROOT/'tests/renderer'/('test_'+name+'.cpp');read(source)
        obj=out/(name+'.o')
        subprocess.run(['g++',*flags,'-MD','-MF',str(obj)+'.d','-c',str(source),'-o',str(obj)],check=True)
        extra=[]
        if name=='local_map_capture_wp1364':
            extra=[str(previous/(unit+'.o')) for unit in ('OsgMyGuiBridge','OsgResourceLowering')]
        executable=out/name
        subprocess.run(['g++','-fsanitize=address,undefined','-Wl,--gc-sections',str(obj),*extra,
            str(OSG/'build-host/lib/libosg.a'),str(OSG/'build-host/lib/libOpenThreads.a'),
            '-lGL','-pthread','-ldl','-o',str(executable)],check=True)
        run=subprocess.run([str(executable)],text=True,stdout=subprocess.PIPE,check=True)
        (out/(name+'.log')).write_text(run.stdout)
        expected='WP1365_GLOBAL_MAP_DEFERRED_PASS' if name.startswith('global') else 'WP1364_LOCAL_MAP_HOST_PASS'
        assert expected in run.stdout;print(run.stdout,flush=True,end='')
        for p in compiled_dependencies(obj):read(p)
        for p in (obj,Path(str(obj)+'.d'),executable,out/(name+'.log')):read(p)
    read(__file__)
    (out/'result.json').write_text(json.dumps(dict(work_package='WP-1365',host_tests_passed=True,
        asan_ubsan=True,actual_capture_callbacks=True,prior_capture_ui_regression_passed=True,
        scene_update_integration_tested=False,gpu_rendering_tested=False,checked_files_sha256=checked),indent=2)+'\n')


if __name__=='__main__':main()

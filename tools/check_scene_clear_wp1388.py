"""Compare actual Scene::clear bodies; model owner release order, not PS3 memory."""
import argparse
import json
from pathlib import Path
import subprocess

from prepare_scene_clear_wp1388 import ROOT, BASE_SHA, digest, transform, clear_body


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); out=args.output.resolve(); assert not out.exists(); out.mkdir(parents=True)
    checked={}
    def watch(path, expected=None):
        path=Path(path).resolve(strict=True); h=digest(path)
        assert expected is None or h==expected,str(path)
        checked[str(path)]=h; return path
    manifest_path=watch(args.source_root/'source-manifest.json')
    m=json.loads(manifest_path.read_bytes()); assert m['baseline_sha256']==BASE_SHA
    for key in ('original','control','candidate','patch','preparer'): watch(m[key],m[key+'_sha256'])
    assert transform(Path(m['control']).read_text())==Path(m['candidate']).read_text()
    harness=watch(ROOT/'tests/world/scene_clear_wp1388.cpp'); watch(__file__)
    variants={}; commands=[]
    for role in ('control','candidate'):
        body=out/(role+'.inc'); body.write_bytes(clear_body(Path(m[role]).read_text()).encode()); watch(body)
        for platform in ('ps3','desktop'):
            exe=out/(platform+'-'+role)
            command=['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',
                '-DWP1388_BODY="'+str(body)+'"']
            if platform=='ps3': command+=['-D__PSL1GHT__=1']
            command += [str(harness),'-o',str(exe)]
            subprocess.run(command,check=True); commands.append(command); watch(exe)
            run=subprocess.run([str(exe)],capture_output=True,text=True)
            for suffix,text in (('.out',run.stdout),('.err',run.stderr)):
                path=Path(str(exe)+suffix); path.write_bytes(text.encode()); watch(path)
            assert not run.stderr,run.stderr
            expected=1 if platform=='ps3' and role=='control' else 0
            assert run.returncode==expected,(exe,run.returncode,run.stdout)
            variants[exe.name]=dict(exit_code=run.returncode,stdout=run.stdout)
            print(exe.name+' exit='+str(run.returncode),flush=True)
    assert variants['desktop-control']==variants['desktop-candidate']
    result=dict(work_package='WP-1388',host_tests_passed=True,actual_scene_clear_body=True,
        asan_ubsan_passed=True,desktop_unchanged=True,
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),
        variants=variants,commands=commands,checked_files_sha256=checked,
        boundary='Actual Scene::clear body with modeled cell, cache and deferred-reference owners. Does not emulate GPU synchronization, memory reclamation amount or concurrent preload workers.',
        runtime_tested=False,physical_ps3_evidence=False)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1388_SCENE_CLEAR_HOST_PASS old_retains_cache=1 candidate_ordered_reclaim=1 desktop_unchanged=1')


if __name__=='__main__': main()

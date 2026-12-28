"""Exercise exact original/candidate dispatch with bounded engine test doubles."""
import argparse
import json
from pathlib import Path
import re
import subprocess

from prepare_tutorial_prompts_wp1386 import ROOT,SOURCE,BASE_SHA,digest,transform


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(); out=args.output.resolve(); assert not out.exists(); out.mkdir(parents=True)
    checked={}
    def watch(path,expected=None):
        path=Path(path).resolve(strict=True); value=digest(path)
        assert expected is None or value==expected,str(path)
        checked[str(path)]=value
        return path
    manifest_path=watch(args.source_root/'source-manifest.json')
    m=json.loads(manifest_path.read_bytes()); assert m['baseline_sha256']==BASE_SHA
    for key in ('original','control','candidate'): watch(m[key],m[key+'_sha256'])
    watch(m['preparer'],m['preparer_sha256'])
    assert transform(Path(m['control']).read_text())==Path(m['candidate']).read_text()
    harness=watch(ROOT/'tests/input/tutorial_prompts_wp1386.cpp')
    watch(SOURCE/'apps/openmw/mwinput/actions.hpp'); watch(__file__)
    watch(SOURCE/'components/misc/notnullptr.hpp')
    variants={}; commands=[]
    for variant in ('control','candidate'):
        source=Path(m[variant]).read_text()
        start=source.index('    void InterpreterContext::messageBox(')
        end=source.index('    void InterpreterContext::report(',start)
        body=out/(variant+'.inc'); body.write_bytes(source[start:end].encode()); watch(body)
        for platform in ('ps3','desktop'):
            exe=out/(platform+'-'+variant)
            command=['g++','-std=c++20','-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',
                '-I'+str(SOURCE),'-DWP1386_BODY="'+str(body)+'"']
            if platform=='ps3': command+=['-D__PSL1GHT__=1']
            command += [str(harness),'-o',str(exe)]
            subprocess.run(command,check=True); commands.append(command); watch(exe)
            run=subprocess.run([str(exe)],capture_output=True,text=True)
            for suffix,text in (('.out',run.stdout),('.err',run.stderr)):
                path=Path(str(exe)+suffix); path.write_bytes(text.encode()); watch(path)
            assert run.returncode in (0,1) and not run.stderr,run.stderr
            cases={name:passed=='1' for name,passed in re.findall(r'WP1386_CASE name=(\S+) passed=([01])',run.stdout)}
            assert len(cases)==14
            variants[exe.name]=dict(cases=cases,exit_code=run.returncode)
            print(exe.name+' '+run.stdout.splitlines()[-1],flush=True)
    failed={k for k,v in variants['ps3-control']['cases'].items() if not v}
    assert failed=={'walk_pad','menu_pad','walk_remapped','menu_remapped'},failed
    assert all(variants['ps3-candidate']['cases'].values())
    assert variants['desktop-control']==variants['desktop-candidate']
    for name,value in checked.items(): assert digest(name)==value,name
    result=dict(work_package='WP-1386',host_tests_passed=True,actual_message_dispatch_body=True,
        asan_ubsan_passed=True,desktop_unchanged=True,expected_control_failures=sorted(failed),
        source_manifest=str(manifest_path),source_manifest_sha256=digest(manifest_path),variants=variants,
        commands=commands,checked_files_sha256=checked,
        boundaries='Synthetic environment, input bindings, reference/script lookup and copying window sink; exact message dispatch body, real action enum and real NotNullPtr return wrapper. No rendered MyGUI, device or game script execution.',
        native_control_reproduced=False,native_runtime_tested=False,physical_ps3_evidence=False,
        hardware_freeze_resolved=False,production_baseline_promoted=False)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1386_HOST_PASS cases=14 old_failures=4 asan_ubsan=1 desktop_unchanged=1')


if __name__=='__main__': main()

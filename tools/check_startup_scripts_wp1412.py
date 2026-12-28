"""Test bounded trace failure handling and additive source transformations."""
import difflib
import json
from pathlib import Path
import re
import subprocess
from prepare_startup_scripts_wp1412 import ROOT, OUT as INPUT, digest, transform, HELPER


def main():
    out=ROOT/'artifacts/diagnostics/wp1412-startup-scripts-host-v1'; assert not out.exists()
    checked={}
    def read(p,expected=None):
        p=Path(p); h=digest(p); assert expected is None or h==expected,str(p)
        checked[str(p)]=h; return p.read_text()
    manifest_path=INPUT/'source-manifest.json'; m=json.loads(read(manifest_path))
    for row in m['files']:
        before=read(row['control'],row['control_sha256']); after=read(row['candidate'],row['candidate_sha256'])
        assert transform(row['relative'],before)==after
        desktop=[]
        for source in (before,after):
            stripped=re.sub(r'^\s*#\s*include[^\n]*$','',source,flags=re.M)
            pre=subprocess.run(['g++','-E','-P','-x','c++','-'],input=stripped,text=True,capture_output=True,check=True).stdout
            desktop.append(re.sub(r'\s+',' ',pre))
        assert desktop[0]==desktop[1],row['relative']
        removed=[x for x in difflib.ndiff(before.splitlines(),after.splitlines()) if x.startswith('- ')]
        assert not removed,removed
    read(HELPER,m['helper_sha256']); read(m['retained_helper'],m['helper_sha256'])
    test=ROOT/'tests/renderer/startup_scripts_wp1412.cpp'; read(test)
    out.mkdir(parents=True)
    command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
        '-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(ROOT),str(test),'-o',str(out/'test')]
    subprocess.run(command,check=True)
    run=subprocess.run([str(out/'test'),str(out/'cases')],text=True,capture_output=True)
    (out/'stdout.txt').write_bytes(run.stdout.encode()); (out/'stderr.txt').write_bytes(run.stderr.encode())
    assert run.returncode==0 and not run.stderr,(run.returncode,run.stdout,run.stderr)
    # Independently reconstruct nesting from the emitted trace, including the
    # explicit target finish. This detects parent restoration/double-exit bugs.
    stack=[]; rows=[]
    for line in (out/'cases/normal.txt').read_text().splitlines():
        r=dict(p.split('=',1) for p in line.split()[1:]); rows.append(r)
        if r['phase']=='startup': continue
        if r['event']=='begin':
            assert int(r['parent'])==(stack[-1] if stack else 0)
            stack.append(int(r['span']))
        else:
            assert stack.pop()==int(r['span'])
            assert int(r['parent'])==(stack[-1] if stack else 0)
    assert not stack
    assert [r['pass'] for r in rows if r['phase']=='pass' and r['event']=='begin']==list('12345')
    for p in out.rglob('*'):
        if p.is_file(): checked[str(p)]=digest(p)
    read(__file__)
    result=dict(work_package='WP-1412',source_manifest_sha256=digest(manifest_path),host_tests_passed=True,
        asan_ubsan=True,actual_trace_writer_tested=True,bounded_startup_trace=True,
        original_operations_retained=True,class_layout_unchanged=True,desktop_preprocessed_tokens_unchanged=True,
        parent_nesting_verified=True,physical_ps3_tested=False,compile_command=command,stdout=run.stdout,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode()); print(run.stdout,end='',flush=True)


if __name__=='__main__': main()

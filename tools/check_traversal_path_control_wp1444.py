"""Recompile unchanged native VFS units with the recovered header before promotion."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
from control_additive_fog_units_wp1319 import ENGINE, isolated_compile, sdk_environment
from relink_scene_heap_census_wp1313 import rule

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'artifacts/diagnostics/wp1444-traversal-source-v13'
OUT=ROOT/'artifacts/diagnostics/wp1444-path-control-v3'
ORIGINAL=Path('/home/kevums/.cache/openmw-ps3/wp410-configure-through-icu-v2/source')
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    OUT.mkdir(exist_ok=False)
    headers=OUT/'headers/components'
    (headers/'bsa').mkdir(parents=True)
    for p in (ORIGINAL/'components/bsa').glob('*.hpp'):
        shutil.copyfile(p,headers/'bsa'/p.name)
    shutil.copyfile(SOURCE/'components/bsa/bsafile.hpp',headers/'bsa/bsafile.hpp')
    (headers/'files').mkdir()
    for name in ['constrainedfilestream.hpp','constrainedfilestreambuf.hpp']:
        shutil.copyfile(SOURCE/'components/files'/name,headers/'files'/name)
    for name in ['istreamptr.hpp','streamwithbuffer.hpp']:
        shutil.copyfile(ORIGINAL/'components/files'/name,headers/'files'/name)
    prior=json.loads((OUT.parent/'wp1444-path-control-v2/result.json').read_text())['units'][0]
    assert prior['exact'] and digest(ENGINE/prior['target'])==prior['original_sha256']
    assert digest(OUT.parent/'wp1444-path-control-v2/filesystemarchive.cpp.obj')==prior['control_sha256']
    results=[prior]
    for unit in ['registerarchives']:
        target='components/CMakeFiles/components.dir/vfs/'+unit+'.cpp.obj'
        old=ENGINE/target
        out=OUT/(unit+'.cpp.obj')
        command=isolated_compile(rule(ENGINE,target),out)
        # Original source retains its local VFS header. Restore production BSA
        # and stream layouts so all object allocation sizes match the baseline.
        command[1:1]=['-I',str(OUT/'headers')]
        run=subprocess.run(command,cwd=ENGINE,env=sdk_environment(command),capture_output=True,text=True)
        (OUT/(unit+'.log')).write_text(run.stdout+run.stderr)
        run.check_returncode()
        equal=digest(old)==digest(out)
        row=dict(target=target,command=command,original_sha256=digest(old),control_sha256=digest(out),exact=equal)
        results.append(row)
        print(unit,'byte-identical native object:',equal,flush=True)
    report=dict(passed=all(r['exact'] for r in results),units=results,
        restored_bsa_header_sha256=digest(SOURCE/'components/bsa/bsafile.hpp'))
    (OUT/'result.json').write_text(json.dumps(report,indent=2)+'\n')
    assert report['passed'], 'Source control does not match the actual native baseline'

if __name__=='__main__': main()

"""Compare actual old/new reference-probe and lookup functions under sanitizers."""
import json
from pathlib import Path
import re
import subprocess
from prepare_startup_ref_cache_wp1413 import ROOT,SOURCE,OUT as INPUT,HELPER,digest,transform,RELATIVES


def function(text,anchor):
    start=text.index(anchor);brace=text.index('{',start);level=1;end=brace+1
    while level:
        if text[end]=='{':level+=1
        if text[end]=='}':level-=1
        end+=1
    return text[start:end]+'\n'


def main():
    out=ROOT/'artifacts/diagnostics/wp1413-startup-ref-cache-host-v1';assert not out.exists()
    checked={}
    def read(p,h=None):
        p=Path(p);actual=digest(p);assert h is None or actual==h,str(p);checked[str(p)]=actual;return p.read_text()
    mpath=INPUT/'source-manifest.json';m=json.loads(read(mpath));sources={}
    for row in m['files']:
        a=read(row['control'],row['control_sha256']);b=read(row['candidate'],row['candidate_sha256'])
        assert transform(row['relative'],a)==b;sources[row['relative']]=(a,b)
        pre=[]
        for text in (a,b):
            text=re.sub(r'^\s*#\s*include[^\n]*$','',text,flags=re.M)
            result=subprocess.run(['g++','-E','-P','-x','c++','-'],input=text,text=True,capture_output=True,check=True).stdout
            pre.append(re.sub(r'\s+',' ',result))
        assert pre[0]==pre[1],row['relative']
    read(HELPER,m['helper_sha256']);read(m['retained_helper'],m['helper_sha256'])
    test=ROOT/'tests/renderer/startup_ref_cache_wp1413.cpp';read(test)
    lower=SOURCE/'components/misc/strings/lower.hpp';read(lower)
    read(SOURCE/'components/misc/strings/algorithm.hpp')
    out.mkdir(parents=True)
    a,b=sources[RELATIVES[2]]
    control=function(a,'    bool Cell::probeNextRef(').replace('Cell::probeNextRef','Cell::controlProbe')
    candidate=function(b,'    bool Cell::probeNextRef(').replace('PS3_REF_NAME(esm.getHStringView())','OpenMWPS3::World::startupReferenceCache().observe(esm.getHStringView())')
    # Prove the only operation added to this original parser is observing the
    # existing NAME view. All ref-number, moved/deleted and reader steps stay.
    assert candidate.replace('OpenMWPS3::World::startupReferenceCache().observe(esm.getHStringView())','esm.getHStringView()')==function(a,'    bool Cell::probeNextRef(')
    adjust=function(a,'        void adjustRefNum(')
    (out/'probe-functions.inc').write_bytes((adjust+control+candidate).encode())
    a,b=sources[RELATIVES[1]]
    original=function(a,'        bool containsRefIdWithoutCaching(').replace('containsRefIdWithoutCaching','controlLookup').replace('ESM::Cell::probeNextRef','ESM::Cell::controlProbe')
    candidate=function(b,'        bool containsRefIdWithoutCaching(').replace('containsRefIdWithoutCaching','candidateLookup')
    (out/'lookup-functions.inc').write_bytes((original+candidate).encode())
    command=['g++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
        '-fno-omit-frame-pointer','-fno-pie','-no-pie','-I'+str(ROOT),'-I'+str(SOURCE),'-I'+str(out),str(test),'-o',str(out/'test')]
    subprocess.run(command,check=True)
    run=subprocess.run([str(out/'test')],text=True,capture_output=True)
    (out/'stdout.txt').write_bytes(run.stdout.encode());(out/'stderr.txt').write_bytes(run.stderr.encode())
    assert run.returncode==0 and not run.stderr,(run.returncode,run.stdout,run.stderr)
    assert run.stdout.startswith('WP1413_CACHE_HOST_PASS ')
    for p in out.rglob('*'):
        if p.is_file():checked[str(p)]=digest(p)
    read(__file__)
    result=dict(work_package='WP-1413',source_manifest_sha256=digest(mpath),host_tests_passed=True,asan_ubsan=True,
        cache_contract_tested=True,fallback_lookup_preserved=True,bounded_startup_cache=True,
        class_layout_unchanged=True,desktop_preprocessed_tokens_unchanged=True,
        actual_lookup_and_probe_functions_extracted=True,reader_adapters_are_synthetic=True,
        physical_ps3_tested=False,compile_command=command,stdout=run.stdout,checked_files_sha256=checked)
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());print(run.stdout,end='',flush=True)


if __name__=='__main__':main()

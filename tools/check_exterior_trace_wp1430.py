"""Exercise the exact scene trace writer with host memory/time adapters."""
import json
from pathlib import Path
import subprocess
from prepare_exterior_recovery_wp1430 import ROOT,OUT as SOURCE,digest

def main():
    out=ROOT/'artifacts/diagnostics/wp1430-exterior-trace-host-v1'; assert not out.exists(); out.mkdir()
    manifest=SOURCE/'source-manifest.json'; record=json.loads(manifest.read_bytes())
    source=Path(record['files'][0]['candidate']); text=source.read_text()
    begin=text.index('    OpenMWPS3::World::ExteriorTransitionRecovery& ps3ExteriorRecovery()')
    end=text.index('    OpenMWPS3::Diagnostic::CellLoadTrace::Memory samplePs3CellLoadMemory()',begin)
    fragment=text[begin:end]
    trace=out/'trace.txt'
    original='/dev_hdd0/tmp/openmw_ps3_w1430_exterior_transition.txt'
    assert fragment.count(original)==1
    fragment=fragment.replace(original,str(trace))
    harness=r'''#include "platform/ps3/world/ExteriorTransitionRecovery.hpp"
#include <cassert>
#include <cerrno>
#include <cstddef>
#include <cstdio>
#include <cstdint>
struct Ps3SceneInsertMemoryInfo { unsigned total=0, available=0; };
int queryPs3SceneInsertMemory(Ps3SceneInsertMemoryInfo* p) { p->available=7340032; return 0; }
long long sysGetSystemTime() { return 123456; }
struct mallinfo { int arena=150000000, uordblks=136000000, fordblks=14000000, keepcost=4096; };
struct mallinfo mallinfo() { return {}; }
'''+fragment+r'''
int main() {
  ps3ExteriorRecovery().begin(); errno=EDOM;
  reportPs3ExteriorTransition("exterior_ready"); assert(errno==EDOM);
  for (int i=0;i<500;++i) { reportPs3ExteriorTransition("blocked",8,1800,0,150,8388608); assert(errno==EDOM); }
  for (int i=0;i<200;++i) reportPs3ExteriorTransition("batch",16+i,1792-i,1,150,8388608);
  for (int visit=0;visit<20;++visit) {
    ps3ExteriorRecovery().begin();
    for(int i=0;i<200;++i) reportPs3ExteriorTransition("batch",16+i,1792-i,1,150,8388608);
  }
  assert(errno==EDOM);
}
'''
    cpp=out/'trace-test.cpp'; cpp.write_bytes(harness.encode()); exe=out/'trace-test'
    command=['g++','-std=c++20','-O1','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
        '-fno-omit-frame-pointer','-I'+str(ROOT),str(cpp),'-o',str(exe)]
    subprocess.run(command,check=True)
    run=subprocess.run([str(exe)],capture_output=True,text=True)
    (out/'test.out').write_bytes((run.stdout+run.stderr).encode()); assert run.returncode==0,run.stderr
    lines=trace.read_text().splitlines()
    assert len(lines)==512 and sum('stage=blocked ' in l for l in lines)==1
    assert sum('generation=1 ' in l for l in lines)==64
    assert all(len(l)<512 and 'lost=0' in l and 'free=14000000' in l for l in lines)
    assert 'sequence=512 generation=8 ' in lines[-1]
    paths=[manifest,source,cpp,exe,trace,out/'test.out',Path(__file__),ROOT/'platform/ps3/world/ExteriorTransitionRecovery.hpp']
    result=dict(work_package='WP-1430',passed=True,asan_ubsan=True,actual_trace_function_extracted=True,
        repeated_blocked_events=500,blocked_records=1,per_entry_limit=64,process_limit=512,
        errno_preserved=True,records_complete=True,compile_command=command,
        checked_files_sha256={str(p):digest(p) for p in paths})
    (out/'result.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1430_TRACE_PASS actual_writer=1 bounded_records=512 repeated_block_suppressed=1 errno_preserved=1')

if __name__=='__main__': main()

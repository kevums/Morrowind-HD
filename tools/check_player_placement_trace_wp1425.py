"""Exercise the actual optional trace spans and preserve original function operations."""
import json
import re
import subprocess
from pathlib import Path
from prepare_player_placement_trace_wp1425 import ROOT, BASE, OUT as SOURCE, PREFIX, transform, digest

OUT=ROOT/'artifacts/diagnostics/wp1425-player-placement-host-v1'

def main():
    assert not OUT.exists(); OUT.mkdir(parents=True)
    manifest=SOURCE/'source-manifest.json'; m=json.loads(manifest.read_bytes())
    checked={str(manifest):digest(manifest)}
    for row in m['files']:
        for role in ('control','candidate'):
            p=Path(row[role]); assert digest(p)==row[role+'_sha256']; checked[str(p)]=digest(p)
        assert transform(Path(row['control']).read_text())[0]==Path(row['candidate']).read_text()
    base=json.loads(BASE.read_bytes())
    helper=next(Path(v['path']) for k,v in base['retained_root_controls'].items() if k.endswith('/StartupScriptTrace.hpp'))
    checked[str(helper)]=digest(helper)
    body=r'''
#include <cassert>
#include <cerrno>
#include <stdexcept>
namespace OpenMWPS3::Diagnostic {
inline std::int64_t testClock() { return 99; }
inline StartupScriptTrace& startupScriptTrace() {
    static StartupScriptTrace trace("trace.txt", testClock); return trace;
}
}
int main() {
    using namespace OpenMWPS3::Diagnostic;
    auto& trace=startupScriptTrace();
    int evaluations=0;
    { PS3_PLACEMENT_SPAN(inactive,"inactive",++evaluations) }
    assert(evaluations==0);
    {
        StartupScriptTrace::Session session(trace);
        errno=EDOM;
        { PS3_PLACEMENT_SPAN(parent,"world_move",true)
          { PS3_PLACEMENT_SPAN(disabled,"not_player",false) }
          { PS3_PLACEMENT_SPAN(child,"move_physics",true)
            PS3_PLACEMENT_DONE(child) }
          PS3_PLACEMENT_DONE(parent)
        }
        assert(errno==EDOM);
        try {
            PS3_PLACEMENT_SPAN(unwind,"unwind",true)
            throw std::runtime_error("expected");
        } catch(const std::runtime_error&) {}
        session.complete();
    }
    { PS3_PLACEMENT_SPAN(inactive,"after_session",++evaluations) }
    assert(evaluations==0 && !trace.active());
}
'''
    cpp=OUT/'trace.cpp'
    cpp.write_text('#include "'+str(helper)+'"\n#define __PSL1GHT__ 1\n'+PREFIX+body)
    command=['g++','-std=c++20','-Wall','-Wextra','-Werror','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer',str(cpp),'-o',str(OUT/'trace-test')]
    subprocess.run(command,check=True)
    subprocess.run([str(OUT/'trace-test')],cwd=OUT,check=True)
    rows=[dict(re.findall(r'(\w+)=([^\s]+)',line)) for line in (OUT/'trace.txt').read_text().splitlines()]
    assert len(rows)==8
    assert [r['phase'] for r in rows]==['startup','world_move','move_physics','move_physics','world_move','unwind','unwind','startup']
    assert rows[3]['result']==rows[4]['result']==rows[7]['result']=='1'
    assert rows[6]['result']=='-1'
    assert rows[2]['parent']==rows[1]['span'] and rows[5]['parent']=='0'
    assert all(r['lost']==r['dropped']=='0' for r in rows)
    # On desktop the same macro calls disappear, including their arguments.
    desktop=OUT/'desktop.cpp'; desktop.write_text(PREFIX+'int main(){ int side=0; PS3_PLACEMENT_SPAN(t,"x",++side) PS3_PLACEMENT_DONE(t) return side; }\n')
    preprocessed=subprocess.check_output(['g++','-E','-P',str(desktop)],text=True)
    assert preprocessed.strip()=='int main(){ int side=0; return side; }'
    for p in (cpp,desktop,OUT/'trace.txt',OUT/'trace-test',Path(__file__).resolve()): checked[str(p)]=digest(p)
    result=dict(work_package='WP-1425',source_manifest_sha256=digest(manifest),
        host_tests_passed=True,asan_ubsan=True,actual_retained_writer=True,
        inactive_arguments_not_evaluated=True,disabled_player_span_silent=True,
        explicit_finish_not_duplicated=True,unwinding_preserved=True,errno_preserved=True,
        original_operations_retained=True,desktop_macro_calls_erased=True,
        native_runtime_tested=False,hardware_freeze_resolved=False,checked_files_sha256=checked)
    (OUT/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print('WP1425_HOST_PASS sanitizer=address,undefined inactive_no_effect=1 nesting=1 unwind=1')

if __name__=='__main__': main()

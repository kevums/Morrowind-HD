"""Compare closed ordinary New Game observations against the physical stall."""
import hashlib
import json
from pathlib import Path
import re
from build_main_stack_wp1428 import ROOT,parameters,code_sections

def main():
    checked={}
    def read(p):
        p=Path(p); data=p.read_bytes(); checked[str(p.resolve())]=hashlib.sha256(data).hexdigest(); return data
    def load(p): return json.loads(read(p))
    def trace(p):
        return [dict(x.split('=',1) for x in line.split()[1:]) for line in read(p).decode().splitlines()]
    hw=trace(ROOT/'reports/hardware/wp1428-new-game-freeze-20260926/openmw_ps3_w1427_bullet_sweep.txt')
    evidence=ROOT/'reports/runtime'
    c=evidence/'wp1428-main-stack-control-0001'; n=evidence/'wp1428-main-stack-mono-0001'
    rows={}
    for role,p,size in [('control',c,65536),('candidate',n,1048576)]:
        closure=load(p/'host-closure.json'); assert closure['owned_processes_stopped'] and closure['exclusive_lease_probe_passed']
        payload=load(p/'post-run-payload-audit.json'); assert payload['passed'] and payload['selected_rpcs3_stopped']
        boot=load(p/'boot-isolation.json'); scoped=load(p/'wp1428-new-game-loader-result.json')
        assert scoped['eboot_sha256']==boot['eboot_sha256'] and boot['explicit_main_stack_bytes']==size
        t=trace(p/'openmw_ps3_w1428_bullet_sweep.txt')
        assert all(int(r['sequence'])==i and r['lost']==r['dropped']=='0' for i,r in enumerate(t,1))
        assert t[1]['phase']=='stack_available' and t[1]['script'].endswith('_b_'+str(size))
        ng=read(p/'openmw_ps3_w1375_new_game_trace.txt').decode()
        log=read(p/'RPCS3.log').decode('utf-8-sig',errors='replace')
        rows[role]=dict(eboot_sha256=boot['eboot_sha256'],stack_record=t[1],bullet_records=len(t),last_record=t[-1],
            runtime_passed=scoped['passed'],failed_checks=[k for k,v in scoped['checks'].items() if not v],
            intro_begun='stage=video_play_begin ' in ng,intro_completed='stage=video_play_end ' in ng,
            new_game_returned='stage=menu_dispatch_return ' in ng,
            emulator_fault_lines=[line for line in log.splitlines() if re.search(r'Access violation|Stack overflow|stack overflow',line)],
            closure=closure)
        if role=='control':
            differences=[]
            for a,b in zip(hw,t):
                differences.extend(dict(sequence=a['sequence'],key=k,physical=a[k],control=b[k])
                    for k in a if k!='sampled_us' and not(k=='script' and a['phase']=='stack_available') and a[k]!=b[k])
            rows[role]['physical_prefix_differences']=differences
            rows[role]['matches_physical_stop']=len(hw)==len(t) and not differences
    iso=ROOT/'artifacts/diagnostics'
    a=read(iso/'wp1428-main-stack-isolated-nativepack-v2/openmw-wp1428-runtime-linked.elf')
    b=read(iso/'wp1428-main-stack-64k-control-isolated-nativepack-v2/openmw-wp1428-runtime-linked.elf')
    p=parameters(a,1048576); parameters(b,65536)
    diffs=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
    assert len(a)==len(b) and diffs==[p['offset']+21] and code_sections(a)==code_sections(b)
    candidate=load(ROOT/'reports/input/wp1428-loader-review-v1.json')
    assert candidate['scoped_passed'] and rows['candidate']['runtime_passed'] and rows['candidate']['new_game_returned']
    report=dict(work_package='WP-1428',candidate_passed=True,both_sessions_closed=True,
        roles=rows,code_identical=True,only_difference='main-thread stack size field',elf_differing_offsets=diffs,
        small_stack_reproduced_physical_boundary=rows['control']['matches_physical_stop'],
        available_stack_bytes_can_differ_between_launch_environments=True,
        physical_ps3_fix_confirmed=False,checked_files_sha256=checked)
    out=ROOT/'reports/input/wp1428-stack-comparison-v1.json'; assert not out.exists()
    out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(candidate_passed=True,control_matches_hardware=rows['control']['matches_physical_stop'],
        control_records=rows['control']['bullet_records'],candidate_records=rows['candidate']['bullet_records'],
        faults=rows['control']['emulator_fault_lines'])))

if __name__=='__main__': main()

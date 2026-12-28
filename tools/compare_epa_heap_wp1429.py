"""Compare the closed small-stack success with the earlier identical-stack failure."""
import hashlib
import json
import subprocess
from pathlib import Path
from prepare_epa_heap_wp1429 import ROOT

def main():
    assert 'rpcs3.exe' not in subprocess.check_output(['tasklist','/FI','IMAGENAME eq rpcs3.exe','/NH'],text=True).lower()
    out=ROOT/'reports/input/wp1429-stack-comparison-v1.json'; assert not out.exists()
    checked={}
    def read(p):
        p=Path(p); b=p.read_bytes(); checked[str(p.resolve())]=hashlib.sha256(b).hexdigest(); return b
    def load(p): return json.loads(read(p))
    def trace(p): return [dict(x.split('=',1) for x in line.split()[1:]) for line in read(p).decode().splitlines()]
    old=ROOT/'reports/runtime/wp1428-main-stack-control-0001'
    new=ROOT/'reports/runtime/wp1429-epa-heap-64k-0001'
    delivery=ROOT/'reports/runtime/wp1429-epa-heap-mono-0001'
    for p in (old,new,delivery):
        c=load(p/'host-closure.json'); assert c['owned_processes_stopped'] and c['exclusive_lease_probe_passed']
        a=load(p/'post-run-payload-audit.json'); assert a['selected_rpcs3_stopped'] and a['passed']
    a=trace(old/'openmw_ps3_w1428_bullet_sweep.txt'); b=trace(new/'openmw_ps3_w1429_bullet_sweep.txt')
    assert len(a)==200 and len(b)>len(a)
    differences=[]
    for x,y in zip(a,b):
        differences.extend(dict(sequence=x['sequence'],key=k,old=x[k],new=y[k]) for k in x if k!='sampled_us' and x[k]!=y[k])
    assert not differences,differences
    assert a[1]['script']==b[1]['script']=='a_49104_b_65536'
    assert a[-1]['phase']=='penetration_depth' and a[-1]['event']=='begin'
    assert b[-1]['phase']=='startup' and b[-1]['result']=='1'
    assert any(r['phase']=='epa_evaluate' and r['event']=='exit' and r['result']=='1' for r in b)
    old_review=load(ROOT/'reports/input/wp1428-stack-comparison-v1.json')
    assert old_review['small_stack_reproduced_physical_boundary']
    reviews=[load(ROOT/f'reports/input/wp1429-loader{x}-review-v1.json') for x in ('','-64k')]
    assert all(r['scoped_passed'] and r['all_owned_sessions_closed'] for r in reviews)
    result=dict(work_package='WP-1429',both_new_observations_passed=True,all_sessions_closed=True,
        prior_stack_fault_reproduced_hardware_boundary=True,old_trace_records=len(a),new_trace_records=len(b),
        identical_first_query_event_prefix=200,identical_query_entry_available_stack_bytes=49104,main_stack_bytes=65536,
        epa_completed_on_small_stack=True,ordinary_intro_and_name_dialog_passed=True,
        exact_delivery_eboot_tested=True,physical_ps3_fix_confirmed=False,
        wp1428_physical_boot_fault_exact_cause_unresolved=True,checked_files_sha256=checked)
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('WP1429_STACK_COMPARISON_PASS matched_failure_prefix=200 available_stack=49104 total_stack=65536 epa_returns=1')
if __name__=='__main__': main()

"""Report closed cache observations without claiming an identical script workload."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--attribution',type=Path,required=True);p.add_argument('--loader-review',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args();assert not args.output.exists()
    checked={}
    def read(p,h=None):
        p=Path(p).resolve(strict=True);raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
        assert h is None or actual==h,str(p);checked[str(p)]=actual;return raw
    def load(p):return json.loads(read(p))
    old=load(ROOT/'reports/input/wp1412-startup-attribution-v1.json')
    old_loader=load(ROOT/'reports/input/wp1412-loader-mono-review-v1.json')
    new=load(args.attribution);new_loader=load(args.loader_review)
    assert old['complete_startup_trace'] and new['complete_startup_trace']
    assert old_loader['scoped_checks_passed'] and new_loader['scoped_checks_passed']
    for report in (old,new,old_loader,new_loader):
        closure=load(Path(report['evidence'])/'host-closure.json')
        assert closure['owned_processes_stopped'] and not closure['rpcs3_running'] and closure['guest_logs_read_only_after_exit']
    evidence=Path(new['evidence']);assert new['eboot_sha256']==new_loader['eboot_sha256']
    text=read(evidence/'openmw_ps3_w1413_reference_cache.txt').decode()
    assert len(text.splitlines())==1 and text.startswith('OPENMW_PS3_STARTUP_REF_CACHE ')
    cache={k:int(v) for k,v in (x.split('=',1) for x in text.split()[1:])}
    assert cache['schema']==cache['allocated']==cache['released']==1
    assert 0<cache['bytes']<=640*1024 and cache['errors']==0
    assert cache['queries']==cache['negatives']+cache['maybe']+cache['builds']
    assert cache['builds']==cache['published']+cache['abandoned']
    assert cache['negatives']>0 and cache['names']>0
    start=next(int(r['sampled_us']) for r in new_loader['new_game_progress'] if r['stage']=='startup_scripts_begin')
    end=next(int(r['sampled_us']) for r in new_loader['new_game_progress'] if r['stage']=='startup_scripts_end')
    assert start<=cache['begin_us']<cache['end_us']<=end
    def signature(report):
        return [(s['phase'],s['script'],s['pass_number'],s['result']) for s in sorted(report['spans'],key=lambda s:s['span'])]
    old_counts, new_counts = Counter(signature(old)), Counter(signature(new))
    control_only, candidate_only = old_counts-new_counts, new_counts-old_counts
    assert control_only == Counter({('compile','bloodmoonScript',2,1):1})
    assert candidate_only == Counter({(phase,'bloodmoonScript',1,1):1 for phase in ('compile','target','execute','run')})
    same_workload = old_counts == new_counts
    assert not same_workload, 'This report must not silently become a controlled comparison'
    def differences(counts):
        return [dict(phase=p,script=s,pass_number=n,result=r,count=c) for (p,s,n,r),c in sorted(counts.items())]
    read(ROOT/'reports/input/wp1413-strict-comparison-rejected-v1.out')
    read(ROOT/'tools/compare_startup_ref_cache_wp1413.py')
    assert not new['non_successful_spans']
    payload_audit=load(evidence/'post-run-payload-audit.json')
    old_payload=load(Path(old['evidence'])/'post-run-payload-audit.json')
    assert payload_audit['passed'] and old_payload['passed']
    assert {x['path']:x['expected_sha256'] for x in payload_audit['owner_files']}=={x['path']:x['expected_sha256'] for x in old_payload['owner_files']}
    rows=[];old_scripts={r['script']:r for r in old['scripts']}
    for r in new['scripts']:
        a=old_scripts[r['script']]
        assert r['compile_calls']==a['compile_calls']
        assert r['runs']==a['runs']+(1 if r['script']=='bloodmoonScript' else 0)
        rows.append(dict(script=r['script'],control_runs=a['runs'],candidate_runs=r['runs'],control_execute_seconds=a['execute_seconds'],
            candidate_execute_seconds=r['execute_seconds'],saved_seconds=a['execute_seconds']-r['execute_seconds']))
    read(__file__)
    result=dict(work_package='WP-1413',cache_accounting_passed=True,same_script_workload=same_workload,
        strict_comparison_passed=False,controlled_speedup_established=False,
        unmatched_control_spans=differences(control_only),unmatched_candidate_spans=differences(candidate_only),
        same_script_span_order=signature(old)==signature(new),same_owned_goty_inputs=True,
        cache=cache,negative_cell_probe_fraction=cache['negatives']/cache['queries'],script_comparison=rows,
        control_startup_seconds=old['startup_seconds'],candidate_startup_seconds=new['startup_seconds'],
        startup_reduction_fraction=1-new['startup_seconds']/old['startup_seconds'],
        control_dispatch_seconds=old_loader['new_game_dispatch_seconds'],candidate_dispatch_seconds=new_loader['new_game_dispatch_seconds'],
        kernel_free_min_control=old_loader['kernel_free_min'],kernel_free_min_candidate=new_loader['kernel_free_min'],
        cell_load_control_seconds=old_loader['cell_phase_seconds']['load_cell'],cell_load_candidate_seconds=new_loader['cell_phase_seconds']['load_cell'],
        native_eboot_sha256=new['eboot_sha256'],physical_ps3_tested=False,hardware_freeze_resolved=False,
        hardware_fps_verified=False,scope='One control and one candidate emulator observation. Same input schedule and content, but different script order and one extra bloodmoonScript execution. Strict comparison rejected. The reported reduction is observational, not a controlled speedup, hardware timing, gameplay FPS, or full gameplay-equivalence claim.',
        checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ('cache','same_script_span_order','control_startup_seconds','candidate_startup_seconds','startup_reduction_fraction','script_comparison','kernel_free_min_control','kernel_free_min_candidate')},indent=2))


if __name__=='__main__':main()

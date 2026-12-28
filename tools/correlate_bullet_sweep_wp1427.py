"""Verify the detailed query belongs to the exact player-placement sweep under test."""
import collections
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
E=ROOT/'reports/runtime/wp1427-bullet-sweep-mono-0001'

def main():
    checked={}
    def read(p):
        data=p.read_bytes(); checked[str(p.resolve())]=hashlib.sha256(data).hexdigest(); return data
    def rows(p): return [dict(x.split('=',1) for x in line.split()[1:]) for line in read(p).decode().splitlines()]
    closed=json.loads(read(E/'host-closure.json'))
    assert closed['owned_processes_stopped'] and closed['exclusive_lease_probe_passed']
    startup=rows(E/'openmw_ps3_w1412_startup_scripts.txt'); bullet=rows(E/'openmw_ps3_w1427_bullet_sweep.txt')
    outer=[r for r in startup if r['phase']=='bullet_convex_sweep']
    inner=[r for r in bullet if r['phase']=='sweep_enter']
    assert len(outer)==len(inner)==2
    assert [r['event'] for r in outer]==[r['event'] for r in inner]==['begin','exit']
    times=lambda rs:[int(r['sampled_us']) for r in rs]
    ob,oe=times(outer); ib,ie=times(inner)
    assert int(bullet[0]['sampled_us'])<ob<ib<ie<oe<int(bullet[-1]['sampled_us'])
    assert all(r['lost']==r['dropped']=='0' for r in bullet)
    assert all(r['result']=='1' for r in bullet if r['event']=='exit')
    counts=collections.Counter(r['phase'] for r in bullet if r['event']=='begin')
    assert counts['candidate_object']==1 and counts['triangle_query']==14 and counts['penetration_depth']==2
    stack=next(r['script'] for r in bullet if r['phase']=='stack_available')
    candidate=next(r['script'] for r in bullet if r['phase']=='candidate_object')
    read(Path(__file__))
    result=dict(work_package='WP-1427',passed=True,exact_first_player_floor_sweep=True,
        outer_sweep_seconds=(oe-ob)/1e6,bullet_session_seconds=(int(bullet[-1]['sampled_us'])-int(bullet[0]['sampled_us']))/1e6,
        records=len(bullet),phase_counts=dict(counts),stack_detail=stack,candidate_detail=candidate,
        no_lost_or_dropped_writes=True,all_spans_returned=True,physical_ps3_tested=False,hardware_freeze_resolved=False,
        limits='Emulator timings include synchronous diagnostic writes; this is not a performance result.',checked_files_sha256=checked)
    p=ROOT/'reports/input/wp1427-sweep-correlation-v1.json'; assert not p.exists(); p.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ('passed','records','stack_detail','candidate_detail','outer_sweep_seconds')}))
if __name__=='__main__': main()

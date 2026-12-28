"""Attribute startup wall intervals using a closed, audited native observation."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path


def parse_trace(text):
    records=[]; spans=[]; stack=[]; begins={}; last=0
    for line in text.splitlines():
        assert line.startswith('OPENMW_PS3_STARTUP_SCRIPT '),line
        row=dict(p.split('=',1) for p in line.split()[1:])
        for k in ('schema','sequence','sampled_us','pass','span','parent','result','lost','dropped'): row[k]=int(row[k])
        assert row['schema']==1 and row['sequence']==len(records)+1
        assert row['sampled_us']>=last>0 or (not records and row['sampled_us']>0)
        last=row['sampled_us']; records.append(row)
        assert row['lost']==row['dropped']==0, 'Incomplete trace cannot support total attribution'
        if row['phase']=='startup':
            assert row['span']==row['parent']==0 and not stack
            continue
        assert row['span']>0 and 1<=row['pass']<=5
        if row['event']=='begin':
            assert row['span'] not in begins and row['parent']==(stack[-1] if stack else 0)
            begins[row['span']]=row; stack.append(row['span'])
        else:
            assert row['event']=='exit' and stack.pop()==row['span']
            start=begins[row['span']]
            assert all(row[k]==start[k] for k in ('phase','parent','script','pass'))
            assert row['parent']==(stack[-1] if stack else 0)
            spans.append(dict(span=row['span'],parent=row['parent'],phase=row['phase'],script=row['script'],
                pass_number=row['pass'],begin_us=start['sampled_us'],end_us=row['sampled_us'],result=row['result'],
                inclusive_seconds=(row['sampled_us']-start['sampled_us'])/1e6))
    assert records and not stack
    assert [r['event'] for r in records if r['phase']=='startup']==['begin','exit']
    assert records[0]['phase']==records[-1]['phase']=='startup' and records[-1]['result']==1
    assert [(s['pass_number'],s['result']) for s in spans if s['phase']=='pass']==[(i,1) for i in range(1,6)]
    children=defaultdict(float)
    for s in spans: children[s['parent']]+=s['inclusive_seconds']
    for s in spans:
        s['exclusive_sampled_seconds']=s['inclusive_seconds']-children[s['span']]
        assert s['exclusive_sampled_seconds']>=-1e-9
    return records,spans


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--evidence',type=Path,required=True); p.add_argument('--loader-review',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True); args=p.parse_args(); assert not args.output.exists()
    checked={}
    def read(path):
        path=Path(path).resolve(strict=True); raw=path.read_bytes(); checked[str(path)]=hashlib.sha256(raw).hexdigest(); return raw
    def load(path): return json.loads(read(path))
    closure=load(args.evidence/'host-closure.json')
    assert closure['owned_processes_stopped'] and not closure['rpcs3_running'] and closure['guest_logs_read_only_after_exit']
    review=load(args.loader_review); assert review['closed_and_audited'] and review['scoped_checks_passed']
    records,spans=parse_trace(read(args.evidence/'openmw_ps3_w1412_startup_scripts.txt').decode())
    startup_begin=next(int(r['sampled_us']) for r in review['new_game_progress'] if r['stage']=='startup_scripts_begin')
    startup_end=next(int(r['sampled_us']) for r in review['new_game_progress'] if r['stage']=='startup_scripts_end')
    interior_begin=next(int(r['sampled_us']) for r in review['cell_records'] if r['stage']=='interior_begin')
    interior_end=next(int(r['sampled_us']) for r in review['cell_records'] if r['stage']=='interior_scope_exit')
    assert startup_begin<=records[0]['sampled_us']<=interior_begin<interior_end<=records[-1]['sampled_us']<=startup_end
    totals=defaultdict(lambda:dict(calls=0,inclusive_seconds=0.0,exclusive_sampled_seconds=0.0))
    scripts=defaultdict(lambda:dict(runs=0,compile_calls=0,run_seconds=0.0,compile_seconds=0.0,target_seconds=0.0,execute_seconds=0.0))
    for s in spans:
        r=totals[s['phase']]; r['calls']+=1
        for k in ('inclusive_seconds','exclusive_sampled_seconds'): r[k]+=s[k]
        if s['phase']=='pass': continue
        r=scripts[s['script']]; r[s['phase']+'_seconds']+=s['inclusive_seconds']
        if s['phase']=='run': r['runs']+=1
        if s['phase']=='compile': r['compile_calls']+=1
    containing=[s for s in spans if s['phase']=='execute' and s['begin_us']<=interior_begin and s['end_us']>=interior_end]
    assert containing
    read(__file__)
    result=dict(work_package='WP-1412',evidence=str(args.evidence.resolve()),eboot_sha256=review['eboot_sha256'],
        closed_and_audited=True,complete_startup_trace=True,records=len(records),spans=spans,
        startup_seconds=(startup_end-startup_begin)/1e6,pre_interior_seconds=(interior_begin-startup_begin)/1e6,
        interior_seconds=(interior_end-interior_begin)/1e6,post_interior_seconds=(startup_end-interior_end)/1e6,
        phase_totals=dict(totals),scripts=sorted([dict(script=k,**v) for k,v in scripts.items()],key=lambda r:-r['run_seconds']),
        longest_executions=sorted([s for s in spans if s['phase']=='execute'],key=lambda s:-s['inclusive_seconds'])[:15],
        executions_containing_first_interior=containing,
        non_successful_spans=[s for s in spans if s['result']!=1],
        scope='Emulator wall intervals including synchronous diagnostic IO. Parent and child spans overlap. Compile measures ScriptManager::compile; other parsers invoked during execution remain in execute. Target measures getTarget only; reference lookups within bytecode remain inside execute.',
        optimization_applied=False,physical_ps3_evidence=False,hardware_freeze_resolved=False,checked_files_sha256=checked)
    args.output.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps({k:result[k] for k in ('records','startup_seconds','pre_interior_seconds','interior_seconds','phase_totals','scripts','executions_containing_first_interior')},indent=2))


if __name__=='__main__': main()

"""Summarize closed-run streaming evidence; no visual or hardware acceptance implied."""
import argparse
import hashlib
import json
from pathlib import Path
import re

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('evidence', type=Path)
    ap.add_argument('--engine', choices=['1430', '1431', '1432', '1433'], required=True)
    args = ap.parse_args()
    evidence = args.evidence.resolve(strict=True)
    proof = evidence/'post-run-payload-audit.json'
    assert json.loads(proof.read_bytes())['selected_rpcs3_stopped']
    trace = evidence/f'openmw_ps3_w{args.engine}_exterior_transition.txt'
    tty = evidence/'TTY.log'
    groups = {}
    for line in trace.read_text().splitlines():
        row = dict(re.findall(r'(\w+)=([^\s]+)', line))
        groups.setdefault(int(row['generation']), []).append(row)
    visits = []
    for generation, rows in groups.items():
        start = next((int(r['sampled_us']) for r in rows if r['stage']=='exterior_ready'), None)
        activations = [r for r in rows if r['stage'] in {'batch', 'blocked'} and int(r['activated'])>0]
        residents = [r for r in rows if r['stage'] in {'batch', 'blocked'}]
        visits.append(dict(generation=generation, records=len(rows),
            activated_in_recorded_batches=sum(int(r['activated']) for r in activations),
            peak_recorded_residents=max((int(r['residents']) for r in residents), default=0),
            first_activation_seconds=(int(activations[0]['sampled_us'])-start)/1e6 if start is not None and activations else None,
            last_residency_record=residents[-1] if residents else None,
            heap_reserve_records=sum(r['stage'] in {'heap_reserved', 'heap_budget'} for r in rows)))
    text = tty.read_text(errors='replace')
    result = dict(engine=args.engine, closed_run=True, generations=visits,
        cell_events=[line for line in text.splitlines() if re.search(r'\b(?:Unloading|Loading) cell ', line)],
        trace_limits_mean_not_full_census=True, physical_ps3_evidence=False,
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (proof, trace, tty)})
    out=evidence/'exterior-transition-summary.json'
    assert not out.exists()
    out.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(visits,indent=2))

if __name__ == '__main__': main()

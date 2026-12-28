"""Resolve large-allocation owners from a closed observation (partial census)."""
from collections import Counter
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ADDR2LINE = '/home/kevums/.local/ps3dev-gcc13-da9c7f75/ppu/bin/ppu-addr2line'

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    parser.add_argument('elf', type=Path)
    args = parser.parse_args()
    directory = ROOT / 'reports/runtime' / args.run
    closure = directory / 'post-run-payload-audit.json'
    if not closure.exists(): closure = directory / 'manual-closure.json'
    assert json.loads(closure.read_text())['selected_rpcs3_stopped']
    live = {}
    checkpoints = []
    counts = Counter()
    allocations = []
    for line in (directory / 'TTY.log').read_text(errors='replace').splitlines():
        if line.startswith('OPENMW_PS3_WP1444_ALLOC '):
            row = dict(re.findall(r'(\w+)=([^ ]+)', line))
            ptr = row['ptr']
            counts[row['event']] += 1
            if row['event'] == 'alloc':
                row['bytes'] = int(row['bytes'])
                row['weight'] = int(row.get('weight', '1'))
                live[ptr] = row
                allocations.append(row)
            else:
                live.pop(ptr, None)
        if line.startswith('OPENMW_PS3_WP1444_OWNER ') or 'Reading save file ' in line:
            checkpoints.append(dict(stage=line, bytes=sum(r['bytes'] for r in live.values()),
                live=list(live.values())))
    callers = sorted({r['caller'] for r in allocations})
    resolved = subprocess.check_output([ADDR2LINE, '-e', str(args.elf), '-f', '-C', *callers], text=True).splitlines()
    assert len(resolved) == len(callers) * 2
    names = dict(zip(callers, [resolved[i] + ' ' + resolved[i+1] for i in range(0, len(resolved), 2)]))
    totals = Counter()
    for row in live.values(): totals[row['caller']] += row['bytes'] * row['weight']
    report = dict(run=args.run, partial_census_minimum_bytes=65536, counts=counts,
        elf_sha256=hashlib.sha256(args.elf.read_bytes()).hexdigest(),
        checkpoints=checkpoints, final_live=list(live.values()), callers=names,
        allocations=allocations)
    output = ROOT / 'reports/input' / f'{args.run}-allocation-owners.json'
    with output.open('x') as stream: json.dump(report, stream, indent=2)
    for caller, size in totals.most_common(30): print(size, caller, names[caller])
    print('Estimated live bytes (weighted samples):', sum(totals.values()), 'events:', dict(counts))
    for row in checkpoints: print(row['bytes'], row['stage'])

if __name__ == '__main__': main()

"""Totals of the helper processor's report lines of a run (the console's switches spu-skin, spu-replay, spu-async, spu-pack).

  python -B claude/v536/run/spusum.py NAME...
"""
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent / 'out'


def numbers(line):
    return {k: float(v) for k, v in re.findall(r'(\w+)=(-?[\d.]+(?:e[+-]?\d+)?)\b', line)}


for name in sys.argv[1:]:
    folder = OUT / name
    text = (folder / 'openmw-claude-spu.txt').read_bytes().replace(b'\0', b'').decode('ascii', 'replace').splitlines()
    print('==', name, next((l.split('stage=modes ')[1] for l in text if 'stage=modes' in l), 'no modes line'))
    for tag, keys in (('CLAUDE_PACK ', 'asked refreshed in_place swaps busy spu_jobs spu_failed compared mismatched disabled writer_failed'),
                      ('CLAUDE_SKIN ', 'calls spu_calls async compared mismatched refused_job refused_limits failures async_off arena_drains'),
                      ('CLAUDE_REPLAY ', 'packets copied batches batches_failed spu_jobs spu_bad spu_compared checked mismatched disabled lapped')):
        rows = [numbers(l) for l in text if tag in l]
        print('  ', tag.strip(), len(rows), 'lines:', '  '.join(f'{k}={sum(r.get(k, 0) for r in rows):.0f}' for k in keys.split()))
    tally = [l for l in text if 'stage=tally' in l]
    if tally:
        r = numbers(tally[-1])
        print('   tally', '  '.join(f'{k}={r.get(k, -1):.0f}' for k in 'state skin_jobs replay_jobs pack_jobs refused busy drains full_waits failed_skin failed_replay failed_pack'.split()))
    left = [re.findall(r'(checked_total|mismatched_total)=(\d+)', l) for f in sorted(folder.glob('openmw-claude-*.txt'))
            for l in f.read_bytes().decode('ascii', 'replace').splitlines() if 'LEFT_COPY' in l]
    print('   left-eye copies', dict(left[-1]) if left and left[-1] else left[-1:])

"""Name the samples of a recording after the report that ended their stretch: python -B relabel.py REC.samples SAMPLER_LOG OUT.samples
A plan prints its results in `report` steps, so the work belongs to the time before the report, up to the step before it."""
import re
import sys
from pathlib import Path

rec, log, out = map(Path, sys.argv[1:4])
events = [(float(a), b) for a, b in re.findall(r'^([\d.]+) s phase (\w*), \d+ samples', log.read_text(errors='replace'), re.M)]
cuts = [(events[i - 1][0], t, name) for i, (t, name) in enumerate(events) if name and i]


def label(t):
    for a, b, name in cuts:
        if a <= t < b:
            return name
    return 'x'


def convert(src, dst):
    cache = {}
    n = 0
    with open(src, encoding='utf-8', errors='replace', newline='') as f, open(dst, 'w', encoding='utf-8', newline='') as g:
        for line in f:
            head = 2 if line.startswith('S ') else 0
            at = line.find('@', head)
            if at < 0 or at > 40 + head or line.startswith('F ') or line.startswith('{'):
                g.write(line)
                continue
            end = line.index(' ', at)
            mark = line[at + 1:end]
            try:
                t = float(mark.rstrip('~?'))
            except ValueError:  # a path read while the script changed it
                continue
            key = int(t * 100)
            if key not in cache:
                cache[key] = label(t)
            g.write(line[:head] + cache[key] + line[at:])
            n += 1
    return n


print(convert(rec, out), 'samples relabelled')
for extra in rec.parent.glob(rec.name + '.*'):
    target = Path(str(out) + extra.name[len(rec.name):])
    print(extra.name, '->', target.name, convert(extra, target))

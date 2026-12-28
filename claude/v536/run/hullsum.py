"""Totals of the boat's ray counters: python -B claude/v536/run/hullsum.py NAME... (- reads a log from the input: cat TTY.log | ... -)
rays = asked of the physics engine; with hull-verify all of them are. doubts = a skipped ray that hits something after all."""
import re
import sys

import rides

LINE = re.compile(r'scope moves=(\d+) segments=(\d+) rays=(\d+) sets=(\d+) largest=(\d+) crowded=(\d+) doubts=(\d+) ms=([\d.]+)')

if __name__ == '__main__':
    for name in sys.argv[1:]:
        tty = sys.stdin.read().splitlines() if name == '-' else rides.load(name)[2]
        rows = [tuple(map(float, m.groups())) for line in tty if (m := LINE.search(line))]
        said = [line[line.find('[PS3Hull]'):][:200] for line in tty if 'excluded segment hits' in line]
        total = lambda k: int(sum(r[k] for r in rows))
        print(f'{name}: {len(rows)} reports, moves {total(0):,} segments {total(1):,} rays {total(2):,} sets {total(3):,} '
              f'largest {int(max((r[4] for r in rows), default=0))} crowded {total(5)} doubts {total(6)}', *said[:5], sep='\n   ')

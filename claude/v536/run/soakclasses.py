"""Block sizes of the game's heap at every census of a soak, and what grew between two of them.

  python -B claude/v536/run/soakclasses.py NAME [FROM TO]      census numbers; default: the first after a full round, and the last
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import go


def read(name):
    log = go.OUT / (name + '-session-full.log')
    text = (log if log.is_file() else go.OUT / name / 'session-full.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace')
    out, first = [], None
    for l in text.split('\n'):
        m = re.search(r' us=(\d+) event=slab_classes .*?kernel=(\d+) arena=(\d+) used=(\d+)', l)
        first = first or (re.search(r' us=(\d+) ', l) and int(re.search(r' us=(\d+) ', l)[1]))
        if not m:
            continue
        at = int(m[1])
        if not out or at - out[-1]['at'] > 2e6:
            out.append(dict(at=at, minute=(at - first) / 6e7, clock='%02d:%02d' % (at // 3600000000 % 24, at // 60000000 % 60), kernel=int(m[2]) / 1048576,
                            arena=int(m[3]) / 1048576, used=int(m[4]) / 1048576, n={}))
        for size, live, spans in re.findall(r'[=,](\d+):(\d+)/(\d+)', l):
            out[-1]['n'][int(size)] = (int(live), int(spans))
    return out


if __name__ == '__main__':
    c = read(sys.argv[1])
    for k, x in enumerate(c):
        print('%2d  minute %6.1f %s  kernel %6.2f arena %6.2f used %6.2f  size 512: %.2f MiB' % (k, x['minute'], x['clock'], x['kernel'], x['arena'], x['used'], x['n'].get(512, (0, 0))[0] * 512 / 1048576))
    if len(sys.argv) > 3:
        a, b = c[int(sys.argv[2])], c[int(sys.argv[3])]
        rows = sorted(((b['n'].get(s, (0, 0))[0] - a['n'].get(s, (0, 0))[0]) * s, s, a['n'].get(s, (0, 0))[0], b['n'].get(s, (0, 0))[0]) for s in set(a['n']) | set(b['n']))
        print('grew most:'); [print('   size %6d  %+8.2f MiB   %7d -> %7d' % (s, d / 1048576, p, q)) for d, s, p, q in rows[::-1][:16]]
        print('shrank most:'); [print('   size %6d  %+8.2f MiB   %7d -> %7d' % (s, d / 1048576, p, q)) for d, s, p, q in rows[:4]]

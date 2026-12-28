"""Code size by family of functions (template arguments left out): python -B families.py SYMBOLS.txt [N] [REGEX]"""
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def plain(name):
    """The name without template and call arguments and without the return type."""
    out, depth, round_ = [], 0, 0
    i = 0
    name = name.replace('operator<<', 'operator_shl').replace('operator>>', 'operator_shr').replace('operator<=>', 'operator_cmp')
    name = re.sub(r'operator(<=|>=|<|>|->\*|->)', 'operator_x', name).replace('(anonymous namespace)', 'anon').replace('{anonymous}', 'anon')
    name = re.sub(r'\[clone [^\]]*\]', '', name)
    for c in name:
        if c == '<':
            depth += 1
        elif c == '>':
            depth -= 1
        elif depth == 0:
            if c == '(':
                round_ += 1
                if round_ == 1:
                    out.append('(')
            elif c == ')':
                round_ -= 1
            elif round_ == 0:
                out.append(c)
    text = ''.join(out).split('(')[0].strip()
    return text.split(' ')[-1] if text else name[:60]


size, count = Counter(), Counter()
total = 0
seen = {}
for line in Path(sys.argv[1]).read_text(errors='replace').splitlines():
    p = line.split(' ', 3)
    if len(p) < 4 or p[2] not in 'tTwWiuV':
        continue
    n = int(p[1], 16)
    if (p[0], n) in seen:      # aliases of one body
        continue
    seen[p[0], n] = 1
    k = plain(p[3])
    size[k] += n
    count[k] += 1
    total += n
print('functions', sum(count.values()), 'bytes', f'{total:,}')
only = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
rows = [(v, k) for k, v in size.items() if not only or only.search(k)]
if only:
    print('chosen', f'{sum(v for v, _ in rows):,}')
for v, k in sorted(rows, reverse=True)[:int(sys.argv[2]) if len(sys.argv) > 2 else 60]:
    print('%11s %6d  %s' % (f'{v:,}', count[k], k[:150]))

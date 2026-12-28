import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from analyze import load, jname, oname, idx, DIAG, finals
name = sys.argv[1]
d = json.load(open(os.path.join(DIAG, name, 'native-build.json'), 'r', encoding='utf-8'))
fb = finals(load('psreal-balmora-delivery-v513-r527b'))
print({k: (v if not isinstance(v, (dict, list)) else f'{type(v).__name__}[{len(v)}]') for k, v in d.items()})
for m in d.get('members', []):
    key = ('game', m['member_index'], m['member'])
    claude_final = fb.get(key, {}).get('after')
    rel = 'before == Claude 5.27 final' if claude_final == m['before_sha256'] else ('slot untouched by Claude 5.27 (before = base object)' if claude_final is None else 'before != Claude 5.27 final (%s)' % claude_final[:12])
    print(f"  {m['member_index']:>3} {m['member']:<28} before={m['before_sha256'][:12]} ({oname(m['before_sha256'])}) after={m['after_sha256'][:12]}  {rel}")
for k in ('split528', 'sources', 'tide535', 'helm', 'mariner', 'parents'):
    if k in d:
        v = d[k]
        print(k, json.dumps(v)[:1500])

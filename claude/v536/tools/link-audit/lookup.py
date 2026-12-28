import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
idx = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.json'), 'r', encoding='utf-8'))
for h in sys.argv[1:]:
    hits = []
    for kind in ('json', 'obj'):
        for full, v in idx[kind].items():
            if full.startswith(h):
                hits.append((kind, full, v))
    print(h, '->', hits if hits else 'UNRESOLVED')

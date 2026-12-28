import json, sys, re
p = sys.argv[1]
keys = sys.argv[2:]
d = json.load(open(p, 'r', encoding='utf-8'))
def ab(x):
    if isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x):
        return x[:12]
    if isinstance(x, dict):
        return {k: ab(v) for k, v in x.items()}
    if isinstance(x, list):
        return [ab(v) for v in x]
    return x
for k in keys:
    v = d[k]
    print(f"## {k}")
    if isinstance(v, list):
        for i, x in enumerate(v):
            print(i, json.dumps(ab(x), separators=(',', ':')))
    else:
        print(json.dumps(ab(v), separators=(',', ':'), indent=None))

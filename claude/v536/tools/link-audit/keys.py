import json, sys
p = sys.argv[1]
d = json.load(open(p, 'r', encoding='utf-8'))
def show(v, depth, maxdepth, prefix=''):
    if isinstance(v, dict):
        for k, x in v.items():
            t = type(x).__name__
            if isinstance(x, (dict, list)):
                print(f"{prefix}{k}: {t}[{len(x)}]")
                if depth < maxdepth:
                    show(x, depth+1, maxdepth, prefix + '  ')
            else:
                s = repr(x)
                if len(s) > 150: s = s[:150] + '...'
                print(f"{prefix}{k}: {s}")
    elif isinstance(v, list):
        if v and depth <= maxdepth:
            x = v[0]
            if isinstance(x, (dict, list)):
                print(f"{prefix}[0]: {type(x).__name__}[{len(x)}]")
                show(x, depth+1, maxdepth, prefix + '  ')
            else:
                s = repr(x)
                if len(s) > 150: s = s[:150] + '...'
                print(f"{prefix}[0]: {s}")
show(d, 0, int(sys.argv[2]) if len(sys.argv) > 2 else 0)

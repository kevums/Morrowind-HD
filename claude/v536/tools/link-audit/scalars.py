import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, os
from analyze import load, jname, oname, idx
A = 'psreal-balmora-delivery-v513-split520-tide535a'
B = 'psreal-balmora-delivery-v513-r527b'
da, db = load(A), load(B)
for k in sorted(set(da) | set(db), key=lambda k: list(da.keys()).index(k) if k in da else 999):
    va, vb = da.get(k), db.get(k)
    if isinstance(va, list) and isinstance(vb, list):
        if va == vb:
            print(f"SAME  {k}: list[{len(va)}]")
        else:
            # common prefix
            n = 0
            while n < min(len(va), len(vb)) and va[n] == vb[n]:
                n += 1
            print(f"DIFF  {k}: 535 list[{len(va)}] vs 527 list[{len(vb)}], common prefix {n}")
    elif isinstance(va, dict) and isinstance(vb, dict):
        if va == vb:
            print(f"SAME  {k}: dict")
        else:
            print(f"DIFF  {k}: dict")
            for kk in sorted(set(va) | set(vb)):
                if va.get(kk) != vb.get(kk):
                    print(f"        {kk}: 535={json.dumps(va.get(kk))[:200]}  527={json.dumps(vb.get(kk))[:200]}")
    else:
        if va == vb:
            s = json.dumps(va)
            extra = ''
            if isinstance(va, str) and len(va) == 64:
                extra = f"  [{jname(va) or oname(va) or 'unresolved'}]"
            print(f"SAME  {k}: {s[:100]}{extra}")
        else:
            ea = eb = ''
            if isinstance(va, str) and len(va) == 64: ea = f" [{jname(va) or oname(va) or 'unresolved'}]"
            if isinstance(vb, str) and len(vb) == 64: eb = f" [{jname(vb) or oname(vb) or 'unresolved'}]"
            print(f"DIFF  {k}: 535={json.dumps(va)[:120]}{ea}  527={json.dumps(vb)[:120]}{eb}")

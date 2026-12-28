import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from analyze import load, jname, oname, idx
A = 'psreal-balmora-delivery-v513-split520-tide535a'
B = 'psreal-balmora-delivery-v513-r527b'
da, db = load(A), load(B)
def nm(h):
    return jname(h) or oname(h) or 'UNRESOLVED'
for key in ('scene_followup_receipts', 'game_unit_receipts'):
    la, lb = da[key], db[key]
    sa, sb = set(la), set(lb)
    print(f"## {key}: 535 n={len(la)} uniq={len(sa)}; 527 n={len(lb)} uniq={len(sb)}; common={len(sa & sb)}")
    print("  only in 535:")
    for i, h in enumerate(la):
        if h not in sb:
            print(f"    [{i}] {h} -> {nm(h)}")
    print("  only in 527:")
    for i, h in enumerate(lb):
        if h not in sa:
            print(f"    [{i}] {h} -> {nm(h)}")
    # order check for common
    ca = [h for h in la if h in sb]; cb = [h for h in lb if h in sa]
    print("  common order identical:", ca == cb)
for key in ('renderer_followups', 'rsx_followups'):
    la, lb = da[key], db[key]
    print(f"## {key}")
    for i in range(max(len(la), len(lb))):
        a = la[i] if i < len(la) else None
        b = lb[i] if i < len(lb) else None
        if a != b:
            for tag, x in (('535', a), ('527', b)):
                if x:
                    print(f"  [{i}] {tag} receipt={x['receipt_sha256']} -> {nm(x['receipt_sha256'])}")
                    for ch in x['changes']:
                        print(f"        {ch['index']} {ch['name']} {ch['before'][:12]} -> {ch['after']} ({oname(ch['after'])})")
print('## allocator_extra_wraps only in 535:', [w for w in da['allocator_extra_wraps'] if w not in db['allocator_extra_wraps']])
print('## allocator_object', da['allocator_object'], db['allocator_object'])
print('## scene_changes', da['scene_changes'], db['scene_changes'])
print('## last 6 scene_followup_receipts 535:')
for h in da['scene_followup_receipts'][-6:]:
    print('   ', h, nm(h))
print('## last 6 scene_followup_receipts 527:')
for h in db['scene_followup_receipts'][-6:]:
    print('   ', h, nm(h))

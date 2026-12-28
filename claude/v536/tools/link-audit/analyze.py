import json, sys, os, re
DIAG = r"H:\OpenMW PS3\openmw-ps3\artifacts\diagnostics"
idx = json.load(open('index.json', 'r', encoding='utf-8'))
def load(link):
    return json.load(open(os.path.join(DIAG, link, 'result.json'), 'r', encoding='utf-8'))
def jname(h):
    v = idx['json'].get(h)
    return ' | '.join(v) if v else None
def oname(h):
    v = idx['obj'].get(h)
    return ' | '.join(v) if v else None

def chains(d):
    """Return ordered list of change steps: dict(group, index, name, before, after, receipt, section)"""
    steps = []
    def add(group, section, ch, receipt=None):
        steps.append({'group': group, 'section': section, 'index': ch.get('index', ch.get('slot')),
                      'name': ch.get('name', ch.get('member')), 'before': ch.get('before'), 'after': ch.get('after'),
                      'receipt': receipt or ch.get('receipt')})
    for ch in d.get('renderer_changes', []):
        add('components', 'renderer_changes', ch, d.get('renderer_receipt_sha256'))
    for ch in d.get('texture_destination_changes', []):
        grp = 'rsx' if ch.get('command_index') == 163 else 'components'
        add(grp, 'texture_destination_changes', ch, d.get('texture_destination_receipt_sha256'))
    for f in d.get('renderer_followups', []):
        for ch in f['changes']:
            add('components', 'renderer_followups', ch, f['receipt_sha256'])
    for f in d.get('rsx_followups', []):
        for ch in f['changes']:
            add('rsx', 'rsx_followups', ch, f['receipt_sha256'])
    for ch in d.get('move_input_changes', []):
        add('move', 'move_input_changes', ch)
    mu = d.get('mygui_unit')
    if mu:
        for ch in mu['changes']:
            add('mygui', 'mygui_unit', ch, mu['receipt_sha256'])
    for key, grp in (('mygui_members', 'mygui'), ('osg_members', 'osg')):
        m = d.get(key)
        if m:
            for r in m['receipts']:
                for ch in r['changes']:
                    add(grp, key, ch, r['receipt_sha256'])
    b = d.get('bullet_sweep')
    if b:
        for ch in b['changes']:
            add('bullet', 'bullet_sweep', ch, b['receipt_sha256'])
    dd = d.get('dds_mip_recovery')
    if dd:
        for ch in dd['changes']:
            add('ddsplugin', 'dds_mip_recovery', ch, dd['receipt_sha256'])
    for ch in d.get('game_followup_changes', []):
        add('game', 'game_followup_changes', ch)
    return steps

def finals(d):
    steps = chains(d)
    fin = {}
    for s in steps:
        key = (s['group'], s['index'], s['name'])
        e = fin.setdefault(key, {'first_before': s['before'], 'after': None, 'steps': []})
        e['after'] = s['after']
        e['steps'].append(s)
    # game_member_changes is the net table for the game archive
    for ch in d.get('game_member_changes', []):
        key = ('game', ch['index'], ch['name'])
        e = fin.setdefault(key, {'first_before': ch['before'], 'after': None, 'steps': []})
        e['net_before'] = ch['before']
        e['net_after'] = ch['after']
        if e['after'] is not None and e['after'] != ch['after']:
            e['mismatch'] = True
        e['after'] = ch['after']
    return fin

if __name__ == '__main__':
    A = 'psreal-balmora-delivery-v513-split520-tide535a'
    B = 'psreal-balmora-delivery-v513-r527b'
    da, db = load(A), load(B)
    fa, fb = finals(da), finals(db)
    keys = sorted(set(fa) | set(fb), key=lambda k: (k[0], k[1] if k[1] is not None else -1, k[2] or ''))
    same = diff = 0
    for k in keys:
        a = fa.get(k); b = fb.get(k)
        ah = a['after'] if a else None
        bh = b['after'] if b else None
        flag = 'SAME' if ah == bh else 'DIFF'
        if flag == 'SAME': same += 1
        else: diff += 1
        print(f"{flag} {k[0]}:{k[1]}:{k[2]}\n   535={ah} obj={oname(ah) if ah else None}\n   527={bh} obj={oname(bh) if bh else None}")
        if flag == 'DIFF':
            for nm, e in (('535', a), ('527', b)):
                if e and e['steps']:
                    s = e['steps'][-1]
                    print(f"     {nm} last step: section={s['section']} before={s['before'][:12] if s['before'] else None} receipt={s['receipt']} -> {jname(s['receipt']) if s['receipt'] else None}")
    print('same', same, 'diff', diff)

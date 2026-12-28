"""Does everybody NPC Schedule still handles hold data of their own in a save? If not, parking the cell would make the mod forget that person.

  python -B claude/v536/run/savefolk.py FILE...      [-v] lists every person

The global script saves 'managed' (keyed by the person) and 'displaced' (keyed by the id); each person's own script saves its state (LUAD).
"""
import struct
import sys
from collections import Counter
from pathlib import Path


def records(data):
    at = 0
    while at + 16 <= len(data):
        size = struct.unpack_from('<I', data, at + 4)[0]
        yield data[at:at + 4].decode('latin1'), data[at + 16:at + 16 + size]
        at += 16 + size


def subs(body):
    at = 0
    while at + 8 <= len(body):
        size = struct.unpack_from('<I', body, at + 4)[0]
        yield body[at:at + 4].decode('latin1'), body[at + 8:at + 8 + size]
        at += 8 + size


def decode(data):
    """components/lua/serialization.cpp: a Lua value; tables as lists of (key, value), objects as ('o', index, content file)."""
    assert data[0] == 0, data[:4]
    at = 1

    def take(form):
        nonlocal at
        values = struct.unpack_from('<' + form, data, at)
        at += struct.calcsize('<' + form)
        return values

    def value():
        nonlocal at
        kind = data[at]; at += 1
        if kind & 0xC0:
            if kind & 0x80:
                size, name = (kind >> 3) & 15, (kind & 7) + 1
            else:
                name = (kind & 63) + 1
                size, = take('I')
            title = data[at:at + name].decode(); at += name
            raw = data[at:at + size]; at += size
            return ('o', *struct.unpack('<Ii', raw)) if title == 'o' else (title, raw)
        if kind & 0x20:
            size = kind & 31
        elif kind == 1:
            size, = take('I')
        elif kind == 0:
            return take('d')[0]
        elif kind == 2:
            return bool(take('B')[0])
        elif kind == 3:
            rows = []
            while data[at] != 4:
                key = value()
                rows.append((key, value()))
            at += 1
            return Table(rows)
        else:
            count = {0x10: '2d', 0x11: '3d', 0x12: '16d', 0x13: '4d', 0x14: '4d', 0x15: '4f'}[kind]
            return take(count)
        text = data[at:at + size].decode('utf-8', 'replace'); at += size
        return text

    result = value()
    assert at == len(data), (at, len(data))
    return result


class Table(list):
    def get(self, key, other=None):
        return next((v for k, v in self if k == key), other)


def look(path, verbose):
    data = Path(path).read_bytes()
    names, world, people, hidden = [], None, {}, set()
    for name, body in records(data):
        if name == 'LUAM':
            last = None
            for sub, value in subs(body):
                if sub == 'LUAP':
                    names.append(value.decode().strip('\0'))
                elif sub == 'LUAS':
                    last = struct.unpack('<i', value)[0]
                elif sub == 'LUAD' and last is not None and names[last] == 'scripts/npcschedule_global.lua' and world is None:
                    world = decode(value)
        elif name == 'CSTA':
            ref = script = ident = None
            for sub, value in subs(body):
                if sub == 'FRMR':
                    ref = struct.unpack('<Ii', value) if len(value) == 8 else None
                    script = None
                elif sub == 'NAME':
                    ident = value.decode('latin1').strip('\0')
                elif sub == 'LUAS':
                    script = struct.unpack('<i', value)[0]
                    if ref is not None:
                        people.setdefault(ref, dict(id=ident, scripts={}, enabled=True))['scripts'][script] = None
                elif sub == 'LUAD' and ref is not None and script is not None:
                    people[ref]['scripts'][script] = value
                elif sub == 'ENAB' and ref is not None and ref in people:
                    people[ref]['enabled'] = value[0] != 0
    # LUAM may stand behind the cells, so the script's number is known only now
    mine = names.index('scripts/npcschedule_npc.lua')
    carry = {ref: p for ref, p in people.items() if mine in p['scripts']}
    own = {ref: decode(p['scripts'][mine]) for ref, p in carry.items() if p['scripts'][mine] is not None}
    if world is None:
        print(Path(path).name, 'no data of the global script'); return
    managed = [(k[1:], v) for k, v in (world.get('managed') or [])]
    displaced = [k for k, v in (world.get('displaced') or [])]
    without = [(ref, v) for ref, v in managed if ref not in own]
    print('%s: carry the script %d, with own data %d %s; the mod handles %d %s, displaced %d; handled WITHOUT own data: %d; night %s home %s' % (
        Path(path).name, len(carry), len(own), dict(Counter(str(t.get('state')) for t in own.values())), len(managed),
        dict(Counter(str(v.get('state')) for _, v in managed)), len(displaced), len(without), world.get('wasNight'), world.get('wasHome')))
    for ref, v in without:
        p = people.get(ref)
        print('   without: ref %s %s global state %s home %s carries %s enabled %s' % (
            ref, p and p['id'], v.get('state'), v.get('homeCellName'), ref in carry, p and p['enabled']))
    ids = {f'0x{(((ref[1] + 1) << 24) | ref[0]) if ref[1] >= 0 else ref[0]:x}': ref for ref in own}
    lone = [d for d in displaced if d not in ids]
    if displaced:
        print('   displaced, own data missing: %d of %d; examples %s, ids of people with data %s' % (len(lone), len(displaced), lone[:4], list(ids)[:4]))
    if verbose:
        state = dict(managed)
        for ref, t in own.items():
            g = state.get(ref)
            print('   %-28s own state %-10s global %-10s enabled %-5s wander %-5s home %s' % (
                carry[ref]['id'], t.get('state'), g and g.get('state'), carry[ref]['enabled'], t.get('savedWander') is not None, t.get('homeCellName')))


for one in sys.argv[1:]:
    if one != '-v':
        look(one, '-v' in sys.argv)

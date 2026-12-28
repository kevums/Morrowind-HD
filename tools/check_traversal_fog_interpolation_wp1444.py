"""Audit the actual RSX input interpolation bits, not only Cg assembly text."""
from pathlib import Path
import hashlib
import json
import math
import struct

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'artifacts/diagnostics'


def instructions(path):
    data = path.read_bytes()
    assert data[:4] == b'FP\0\0'
    offset = struct.unpack_from('>I', data, 20)[0]
    while offset < len(data):
        raw = struct.unpack_from('>4I', data, offset)
        words = [((x << 16) & 0xffffffff) | (x >> 16) for x in raw]
        yield dict(offset=offset, opcode=(words[0] >> 24) & 63,
                   input=(words[0] >> 13) & 15,
                   reads_input=any((x & 3) == 1 for x in words[1:]),
                   disables_pc=bool(words[3] & 0x80000000))
        if words[0] & 1:
            break
        offset += 32 if any((x & 3) == 2 for x in words[1:]) else 16


def main():
    rows = []
    for name in ('world_lit','terrain_base','terrain_blend'):
        paths = [ART / ('wp1444-radial-fog-'+version) / 'radial' / (name+'.fpo')
                 for version in ('v1','v2')]
        coord = 6 if name == 'terrain_blend' else 5
        old, new = [[i for i in instructions(p) if i['reads_input'] and i['input'] == coord]
                    for p in paths]
        assert any(i['opcode'] == 5 and i['disables_pc'] for i in old), name
        assert len(new) == 1 and new[0]['opcode'] == 1 and not new[0]['disables_pc'], name
        # Reject the previous implementation as a negative control.
        assert not (len(old) == 1 and old[0]['opcode'] == 1 and not old[0]['disables_pc'])
        rows.append(dict(name=name,before=old,after=new,
            sha256=[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]))
    # At the selected boundary, view position divided by clip W is approximately
    # unit scale and would incorrectly produce zero fog instead of full coverage.
    cases = []
    for end in (2048.,4096.,6144.):
        for angle in (0.,0.4,0.7):
            x,z = end*math.sin(angle),-end*math.cos(angle)
            start,scale = end*.28,1/(end*.72)
            correct = max(0.,min(1.,(math.hypot(x,z)-start)*scale))
            disabled = max(0.,min(1.,(math.hypot(x/-z,z/-z)-start)*scale))
            assert math.isclose(correct,1.) and disabled == 0.
            cases.append(dict(end=end,angle=angle,correct=correct,disabled=disabled))
    out = ROOT/'reports/renderer/wp1444-fog-interpolation-check.json'
    with out.open('x') as stream:
        json.dump(dict(passed=True,shaders=rows,boundary_cases=cases,
                       native_visual_result_required=True),stream,indent=2)
    print('PASS: three native input MOVs preserve perspective correction; old DP3 reads rejected')


if __name__ == '__main__': main()

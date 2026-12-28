"""What the text constants of a linked program consist of: python -B strings.py LINK_LABEL (WSL or Windows)"""
import re
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2] / 'openmw-ps3/artifacts/diagnostics' / ('psreal-balmora-delivery-v513-split520-' + sys.argv[1]) / 'game.elf'
f = G.open('rb')
h = f.read(64)
shoff, shentsize, shnum, shstr = struct.unpack('>Q', h[40:48])[0], *struct.unpack('>HHH', h[58:64])
f.seek(shoff)
raw = f.read(shentsize * shnum)
sec = [struct.unpack('>IIQQQQIIQQ', raw[i * shentsize:i * shentsize + 64]) for i in range(shnum)]
f.seek(sec[shstr][4])
names = f.read(sec[shstr][5])
for s in sec:
    name = names[s[0]:names.index(b'\0', s[0])].decode()
    if s[2] & 2:   # allocated
        print('%-22s %12s addr %x' % (name, f'{s[5]:,}', s[3]))
    if name == '.rodata':
        f.seek(s[4])
        data = f.read(s[5])
text = [(m.start(), m[0]) for m in re.finditer(rb'[\x09\x0a\x0d\x20-\x7e]{4,}\0', data)]
total = sum(len(b) for _, b in text)
print('strings', len(text), 'bytes', total)
kinds = Counter()
count = Counter()
def kind(b):
    if b'[with ' in b:
        return 'signature with template arguments: ' + ('sol' if b'sol::' in b else 'other')
    if re.search(rb'\b(sol|MWLua|LuaUtil)::', b):
        return 'names of Lua types'
    if len(b) > 200:
        return 'long text'
    if re.match(rb'N?St|^[NS]?[0-9K]*[A-Z0-9][A-Za-z0-9_]*E?\0$', b) and re.search(rb'\d[a-zA-Z_]{3}', b) and (b.startswith((b'N', b'*N', b'St', b'Z', b'*Z')) or b[:1].isdigit()):
        return 'type names (typeinfo)'
    if b'%' in b:
        return 'formats'
    return 'other'
for _, b in text:
    k = kind(b)
    kinds[k] += len(b)
    count[k] += 1
for k, v in kinds.most_common():
    print('%10s %7d  %s' % (f'{v:,}', count[k], k))
print()
for n, b in sorted(((len(b), b) for _, b in text), reverse=True)[:12]:
    print(n, b[:230])

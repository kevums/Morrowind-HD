"""Call stacks of the game's Lua state, read from outside like sampler.py's native ones (Lua 5.4.8, 64-bit, big endian).

Reader(rd, base, link).stack() -> [(function id, line), ...], innermost first; C functions are left out.
A function id indexes .functions: (source, first line). The saved position of the innermost frame can be a few
instructions old: the interpreter stores it only before steps that can fail or call.
"""
from pathlib import Path
import re
import struct

ROOT = '_ZN6MWBase11Environment5sThisE'


class Reader:
    def __init__(self, rd, base, link):
        self.rd, self.base = rd, base
        text = (Path(link) / 'game.map').open(errors='replace')
        self.root = next(int(m[1], 16) for m in (re.match(r'\s+(0x[0-9a-f]+)\s+%s\s*$' % ROOT, l) for l in text) if m)
        self.protos, self.functions, self.ids = {}, [], {}
        self.L = self.find()

    def get(self, address, size):
        return self.rd(self.base + address, size) if 0 < address < 0xE0000000 else b''

    def q(self, address):
        d = self.get(address, 8)
        return struct.unpack('>Q', d)[0] if len(d) == 8 else 0

    def find(self):
        """The main lua_State hangs somewhere in the LuaManager, itself named by the engine's Environment."""
        env = self.get(self.q(self.root), 0x100)
        seen = set()
        for i in range(0, len(env) - 7, 8):
            manager = struct.unpack_from('>Q', env, i)[0]
            block = self.get(manager, 0x800) if manager % 8 == 0 else b''
            for j in range(0, len(block) - 7, 8):
                p = struct.unpack_from('>Q', block, j)[0]
                if p in seen or p % 8 or not 0x10000 < p < 0xE0000000:
                    continue
                seen.add(p)
                s = self.get(p, 0x60)
                if len(s) < 0x60 or s[8] != 8:   # LUA_VTHREAD
                    continue
                top, g, ci, last, stack = struct.unpack_from('>5Q', s, 16)
                if stack < top <= last and (last - stack) % 16 == 0 and self.get(g, 8) and self.get(ci, 8):
                    return p
        return 0

    def lines(self, p):
        """Line of every instruction of a prototype (ldebug.c: luaG_getfuncline)."""
        d = self.get(p, 0x80)
        code, info, count = struct.unpack_from('>i', d, 24)[0], struct.unpack_from('>i', d, 28)[0], struct.unpack_from('>i', d, 40)[0]
        first = struct.unpack_from('>i', d, 44)[0]
        start, _, _, lineinfo, absinfo = struct.unpack_from('>5Q', d, 64)
        source = struct.unpack_from('>Q', d, 112)[0]
        name = '?'
        if source:
            t = self.get(source, 24)
            size = t[11] if t[11] != 255 else struct.unpack_from('>Q', t, 16)[0]
            name = self.get(source + 24, min(size, 300)).decode('utf-8', 'replace')
        table = []
        if 0 < info <= 200000:
            raw = struct.unpack('>%db' % info, self.get(lineinfo, info).ljust(info, b'\0'))
            absolute = dict(struct.iter_unpack('>ii', self.get(absinfo, 8 * count))) if count else {}
            line = first
            for pc, step in enumerate(raw):
                line = absolute.get(pc, line) if step == -128 else line + step
                table.append(line)
        return start, code, table, (name, first)

    def stack(self, limit=60):
        ci = self.q(self.L + 32)
        out = []
        for _ in range(limit):
            d = self.get(ci, 64)
            if len(d) < 64:
                break
            func, _, previous = struct.unpack_from('>3Q', d, 0)
            pc, status = struct.unpack_from('>Q', d, 32)[0], struct.unpack_from('>H', d, 62)[0]
            if not status & 2 and previous:   # a Lua function
                closure = self.q(func)
                p = self.q(closure + 24)
                known = self.protos.get(p)
                if known is None and p:
                    try:
                        start, code, table, key = self.lines(p)
                    except (struct.error, IndexError, MemoryError, OverflowError):
                        break
                    if key not in self.ids:
                        self.ids[key] = len(self.functions)
                        self.functions.append(key)
                    known = self.protos[p] = (start, table, self.ids[key], key[1])
                if known:
                    at = (pc - known[0]) // 4 - 1
                    out.append((known[2], known[1][at] if 0 <= at < len(known[1]) else known[3]))
            ci = previous
            if not ci:
                break
        return out

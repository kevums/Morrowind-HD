"""Which scripts does the game run for objects whose cell is not in memory? Reads the script list out of MY OWN running emulator (read only).

    python -B claude/v536/run/scripts_watch.py [SECONDS between looks]        writes logs/scripts-watch.log, one line whenever something changes

Background (2026-12-23, run folk-off): teleportNotPlayer (mwlua/objectbindings.cpp) puts the script of an object that a mod places into the
world's list of running scripts even when the cell is not active. Upstream never drops a cell's objects; cell parking does, and then the list
points into freed memory. An entry is
    active    its cell belongs to the scene
    asleep    its cell is loaded, but not active: harmless as long as the cell stays
    DANGLING  its cell is not loaded any more: the script reads and writes freed memory in every frame

The offsets are those of link take539q (5.39), EBOOT 4882e243. Only the place of MWBase::Environment::sThis moves from link to link:
environments.json {link: address}, from nm; the reader takes the one with which the list makes sense.
"""
import ctypes
import json
import re
import struct
import sys
import time
from collections import Counter
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mine                                                                           # noqa: E402

LOG = HERE.parent / 'logs/scripts-watch.log'
LOCK = HERE.parents[1] / 'rpcs3.lock'
BASE = 0x300000000                                                                    # RPCS3.log: vm::g_base_addr
ENVIRONMENTS = HERE / 'environments.json'                                             # {link: address of MWBase::Environment::sThis}
WORLD, SCENE = 0, 16                                                                  # its members
SCRIPTS = 480                                                                         # MWWorld::World::getLocalScripts
STATE, LOADED = 224, 2                                                                # MWWorld::CellStore::getState
POSITION = 296 + 120                                                                  # LiveCellRefBase::mData, RefData::getPosition

kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.OpenProcess.restype = wintypes.HANDLE
kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
kernel.CloseHandle.argtypes = [wintypes.HANDLE]


class Gone(Exception):
    pass


class Game:
    def __init__(self, pid):
        self.handle = kernel.OpenProcess(0x0010 | 0x1000, False, pid)                 # read memory, ask for its state; nothing else
        self.link = None
        if not self.handle:
            raise Gone(pid)

    def close(self):
        kernel.CloseHandle(self.handle)

    def read(self, at, size):
        if not 0x10000 <= at < 0xE0000000:
            raise Gone(f'{at:#x}')
        data, got = ctypes.create_string_buffer(size), ctypes.c_size_t()
        if not kernel.ReadProcessMemory(self.handle, BASE + at, data, size, ctypes.byref(got)) or got.value != size:
            raise Gone(f'{at:#x}')
        return data.raw

    def pointer(self, at):
        return struct.unpack('>Q', self.read(at, 8))[0]

    def text(self, at):
        start, size = struct.unpack('>QQ', self.read(at, 16))
        return self.read(start, size).decode('cp1252', 'replace') if 0 < size < 200 else ''

    def active(self, scene):
        """The cells of the scene: std::set<CellStore*> at Scene+8."""
        cells, todo = set(), [self.pointer(scene + 24)]
        while todo and len(cells) < 64:
            node = todo.pop()
            if node:
                left, right, value = struct.unpack('>QQQ', self.read(node + 16, 24))
                cells.add(value)
                todo += [left, right]
        return cells

    def look(self):
        for link, at in ([self.link] if self.link else json.loads(ENVIRONMENTS.read_text()).items()):
            try:
                found = self.list(int(at, 16))
            except Gone:
                continue
            self.link = (link, at)
            return found
        raise Gone('no link fits yet')

    def list(self, at):
        environment = self.pointer(at)
        world, scene = self.pointer(environment + WORLD), self.pointer(environment + SCENE)
        if not world or not scene:
            raise Gone('no world')
        head = world + SCRIPTS
        first, _, count = struct.unpack('>QQQ', self.read(head, 24))
        cells, entries, node = self.active(scene), [], first
        while node != head and len(entries) < 4000:
            after, _, name, kind, ref, cell, box = struct.unpack('>QQQB7xQQQ', self.read(node, 56))
            try:
                script = self.text(name) if kind == 2 else f'kind{kind}'
            except Gone:
                script = '?'
            state = struct.unpack('>I', self.read(cell + STATE, 4))[0] if cell else -1
            try:
                x, y, z = struct.unpack('>3f', self.read(ref + POSITION, 12))
                where = f'{x:.0f},{y:.0f},{z:.0f}' if all(abs(v) < 1e7 for v in (x, y, z)) else 'garbage'
            except Gone:
                where = 'unreadable'
            entries.append(('active' if cell in cells else 'asleep' if state == LOADED else 'DANGLING', script, f'{ref:08x}', where, bool(box)))
            node = after
        if len(entries) != count or node != head:
            raise Gone('the list changed while it was read')
        if not count or not cells:                                                    # the title screen, or another link's address
            raise Gone('nothing there')
        return entries, len(cells)


def main():
    pause = float(sys.argv[1]) if len(sys.argv) > 1 else 3
    log = LOG.open('a', encoding='utf-8', newline='\n')
    game = last = pid = None
    asked = 0
    while True:
        now = pid
        if not game or time.time() - asked > 15:
            asked = time.time()
            now = next((p for p, path in mine.emulators().items() if path and path.is_relative_to(mine.WORK)), None)
        if now != pid:
            if game:
                game.close()
            game, pid, last = None, now, None
            if pid:
                run = re.sub(r'.*go\.py ', '', LOCK.read_text().strip()) if LOCK.exists() else '?'
                print(f'=== {time.strftime("%Y-%m-%d %H:%M:%S")} {run} pid {pid}', file=log, flush=True)
        if pid:
            try:
                game = game or Game(pid)
                entries, cells = game.look()
                kinds = Counter(e[0] for e in entries)
                bad = sorted(e for e in entries if e[0] != 'active')
                key = (kinds['asleep'], kinds['DANGLING'], tuple(e[:3] for e in bad))
                if key != last:
                    last = key
                    print(f'{time.strftime("%H:%M:%S")} {game.link[0]} scripts={len(entries)} cells={cells} active={kinds["active"]} asleep={kinds["asleep"]} DANGLING={kinds["DANGLING"]}'
                          + ''.join(f'\n    {k} {s} ref={r} at={w}{" in a container" if b else ""}' for k, s, r, w, b in bad[:40]), file=log, flush=True)
            except Gone:
                pass
        time.sleep(pause if pid else 5)


if __name__ == '__main__':
    main()

"""Which threads of our emulator use the processor: tells a program that does more from a PC that does it more slowly.

  python -B claude/v536/run/threads.py             until queue.log says that the list has ended, at most ten hours; log: claude/v536/logs/threads.tsv
  python -B claude/v536/run/threads.py NAME...     mean of these finished runs, thread by thread, in threads (1.00 = one always busy)
"""
import collections
import ctypes
from ctypes import wintypes
from datetime import datetime
import json
from pathlib import Path
import re
import sys
import time

import mine

LOGS = Path(__file__).resolve().parents[1] / 'logs'
LOG = LOGS / 'threads.tsv'
k = ctypes.WinDLL('kernel32', use_last_error=True)
k.CreateToolhelp32Snapshot.restype = k.OpenThread.restype = wintypes.HANDLE
k.CloseHandle.argtypes = (wintypes.HANDLE,)
k.GetThreadDescription.argtypes = (wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p))
k.LocalFree.argtypes = (ctypes.c_void_p,)


class Entry(ctypes.Structure):
    _fields_ = [('size', wintypes.DWORD), ('usage', wintypes.DWORD), ('tid', wintypes.DWORD), ('pid', wintypes.DWORD), ('base', wintypes.LONG), ('delta', wintypes.LONG), ('flags', wintypes.DWORD)]


k.Thread32First.argtypes = k.Thread32Next.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
k.GetThreadTimes.argtypes = (wintypes.HANDLE,) + (ctypes.POINTER(ctypes.c_ulonglong),) * 4


def threads(pid):
    """{thread id: (name, processor time in seconds)}"""
    snap, entry, found = k.CreateToolhelp32Snapshot(4, 0), Entry(ctypes.sizeof(Entry)), {}
    more = k.Thread32First(snap, ctypes.byref(entry))
    while more:
        if entry.pid == pid:
            handle = k.OpenThread(0x0800, False, entry.tid)
            if handle:
                t, name = [ctypes.c_ulonglong() for _ in range(4)], ctypes.c_wchar_p()
                k.GetThreadDescription(handle, ctypes.byref(name))
                if k.GetThreadTimes(handle, *map(ctypes.byref, t)):
                    found[entry.tid] = (name.value or '-', (t[2].value + t[3].value) / 1e7)
                k.LocalFree(ctypes.cast(name, ctypes.c_void_p))
                k.CloseHandle(handle)
        more = k.Thread32Next(snap, ctypes.byref(entry))
    k.CloseHandle(snap)
    return found


def shares(old, new, seconds):
    total = collections.Counter()
    for tid, (name, used) in new.items():
        total[re.sub(r'0x[0-9a-fA-F]+|\d{3,}', '#', name)] += (used - old.get(tid, (name, 0.0))[1]) / seconds
    return total


def record():
    ends = (LOGS / 'queue.log').read_text().count('queue ended')
    until = time.time() + 36000
    pid, old, at = None, {}, 0.0
    while time.time() < until and (LOGS / 'queue.log').read_text().count('queue ended') == ends:
        now = next((p for p, path in mine.emulators().items() if path and path.is_relative_to(mine.WORK)), None)
        new, when = (threads(now), time.time()) if now else ({}, time.time())
        if now and now == pid and old:
            busy = [(s, n) for n, s in shares(old, new, when - at).most_common(14) if s > 0.01]
            with LOG.open('a', encoding='utf-8', newline='\n') as out:
                print(f'{datetime.now():%Y-%m-%d %H:%M:%S}', now, *(f'{n}={s:.3f}' for s, n in busy), sep='\t', file=out)
        pid, old, at = now, new, when
        time.sleep(10)


def show(names):
    rows = [line.split('\t') for line in LOG.read_text(encoding='utf-8').splitlines()]
    table, columns = collections.defaultdict(dict), []
    for name in names:
        path = mine.WORK / 'claude/v536/run/out' / name / 'run.json'
        run = json.loads(path.read_text(encoding='utf-8'))
        end = path.stat().st_mtime
        start = next((mine.WORK / 'openmw-ps3' / run['run']).rglob('stdout.txt')).stat().st_ctime
        got = [r for r in rows if start + 90 <= datetime.strptime(r[0], '%Y-%m-%d %H:%M:%S').timestamp() <= end - 15]      # play begins after about 90 s
        columns.append(f'{name} ({len(got)})')
        for r in got:
            for item in r[2:]:
                thread, share = item.rsplit('=', 1)
                table[thread][columns[-1]] = table[thread].get(columns[-1], 0) + float(share) / len(got)
    print('%-44s' % 'thread', *(f'{c:>18s}' for c in columns))
    for thread, by in sorted(table.items(), key=lambda t: -max(t[1].values()))[:22]:
        print('%-44s' % thread[:44], *(f'{by.get(c, 0):18.3f}' for c in columns))


if __name__ == '__main__':
    if sys.argv[1:] == ['--test']:
        import os
        a = threads(os.getpid()); time.sleep(0.2); print(shares(a, threads(os.getpid()), 0.2))
    else:
        show(sys.argv[1:]) if sys.argv[1:] else record()

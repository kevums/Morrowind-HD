"""Shared parsing helpers (read-only against the workspace)."""
from pathlib import Path
import re, csv
from datetime import datetime, timezone

BASE = Path(r'H:\OpenMW PS3\openmw-ps3\reports\hardware\frame-targets')
PULLS = {
    '534': '20261222-033220Z',
    '534s': '20261222-033156Z-subset',
    '532': '20261222-003523Z',
    '532a': '20261222-003500Z',
    '531b': '20261222-001315Z',
    '531w': '20261221-234930Z',
    '528': '20261221-210125Z',
    '519': '20261221-030350Z',
}
MIB = 1048576.0
KV = re.compile(r'(?:^| )(\w+)=([^ ]*)')


def path(key, name):
    return BASE / PULLS.get(key, key) / name


def session(key, name='openmw-ps3-session.log'):
    p = path(key, name)
    out = []
    for n, line in enumerate(p.read_text(encoding='utf-8-sig', errors='replace').splitlines(), 1):
        r = dict(KV.findall(line))
        r['_line'] = n
        r['_raw'] = line
        r['_tag'] = line.split(' ', 1)[0]
        for k in ('seq', 'us', 'kernel', 'arena', 'used', 'free', 'a', 'b', 'c', 'd', 'lost', 'blocks', 'trim', 'mmap'):
            if k in r:
                try:
                    r[k] = int(r[k])
                except ValueError:
                    pass
        out.append(r)
    return out


def utc(us):
    return datetime.fromtimestamp(us / 1e6, tz=timezone.utc).strftime('%H:%M:%S.%f')[:-3]


def utcd(us):
    return datetime.fromtimestamp(us / 1e6, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]


def mib(v):
    return round(v / MIB, 2)


def table(key, name='openmw-ps3-performance.tsv'):
    p = path(key, name)
    rows = []
    with p.open(encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            rows.append({k: (int(v) if re.fullmatch(r'-?\d+', v or '') else v) for k, v in row.items()})
    return rows


def lines(key, name):
    return path(key, name).read_text(encoding='utf-8-sig', errors='replace').splitlines()

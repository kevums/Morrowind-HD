"""What a soak keeps from round to round: size of the save, memory left after the load has cleared the world, frame rate while rowing.

  python -B claude/v536/run/soakrounds.py NAME          (also while it runs)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim
import go

MIB = 1048576


def lines(name):
    log = go.OUT / (name + '-session-full.log')
    return (log if log.is_file() else go.OUT / name / 'session-full.log').read_bytes().replace(b'\0', b'').decode('utf-8', 'replace').split('\n')


def values(line):
    return {k: int(v) for k, v in re.findall(r' (us|kernel|arena|used|free|a|b|c|d)=(\d+)', line)}


def main(name):
    rows, size, commit = [], 0, 0
    for line in lines(name):
        if 'event=load_record ' in line and 'record_complete' in line:
            size = values(line)['a']
        elif 'event=reload_reclaim ' in line:
            rows.append(dict(values(line)))
        elif 'event=load_record ' in line:
            pass
        if rows and 'size' not in rows[-1] and 'record_complete' in line:
            rows[-1]['size'] = size
    print('load  minute  save KiB  used after  change  arena  kernel before  after')
    for n, r in enumerate(rows):
        print('%4d %7.1f %9.1f %11.3f %+7.3f %6.2f %14.2f %6.2f' % (
            n + 1, (r['us'] - rows[0]['us']) / 6e7, r.get('size', 0) / 1024, r['used'] / MIB,
            (r['used'] - rows[n - 1]['used']) / MIB if n else 0, r['arena'] / MIB, r['a'] / MIB, r['b'] / MIB))


main(sys.argv[1])

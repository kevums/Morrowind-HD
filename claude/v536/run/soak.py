"""A long run of a link with both mods, for memory over hours (Windows Python).

  python -B claude/v536/run/soak.py NAME --link count536a [--loops 40] [--hours 2.2] [go.py's options]

Every loop is about three minutes of play: board the gondola, row, scrape the shoal, all views, stand up, three towns and two
halls among people, the inventory window, save and load, back to the dock. The towns and halls change from loop to loop, the
dock does not: `loops.py NAME` shows the memory there after every loop. go.py stays as it is. This file lifts the launcher's
15-minute rule in the run's own copy and follows the game's log, which starts a new file now and then.
"""
import re
import sys
import threading
import time

import go
import plans
from plans import DOCK, report

TOWNS = ((-3, -2), (-2, 6), (3, -10), (-2, -9), (-2, 2), (2, -13), (6, -6), (-11, 11), (17, 4), (0, -7), (13, -8), (-3, 12),
         (7, 22), (14, -13), (4, -12), (-8, 3), (13, 14))
HALLS = [hall for n, hall in enumerate(plans.HALLS) if n not in (12, 15)]       # those two are misspelled: no such halls in the game
SEQ = re.compile(rb'\bseq=(\d+)\b')
RULE = "if ($ObservationSeconds -gt 900 -and $HostPpu -ne 'LLVM' -and -not $BalmoraCircuit) {"
WHOLE = '$p536text = [IO.StreamReader]::new($p536).ReadToEnd()'
TAIL = ('if ($p536.Length -gt 262144) { [void]$p536.Seek(-262144, [IO.SeekOrigin]::End) }; '
        '$p536text = [IO.StreamReader]::new($p536).ReadToEnd()')


def plan(loops):
    wait = lambda s, **more: dict(op='wait', s=s, **more)
    steps = [dict(op='safe'), DOCK, wait(8), report('dock0')]
    for n in range(1, loops + 1):
        steps += [DOCK, wait(3), dict(op='board'), wait(2), dict(op='pose', x=142835, y=38590, yaw=0), wait(2),
                  dict(op='drive', throttle=1, s=6, keep=True), dict(op='drive', throttle=1, steer=1, s=2.5, keep=True),
                  dict(op='pose', x=142586, y=42000, yaw=-0.05), wait(2), dict(op='drive', throttle=1, s=10, keep=True),
                  dict(op='drive', throttle=-1, s=3, keep=True), *[dict(op='view'), wait(1)] * 3,
                  dict(op='pose', x=142835, y=38590, yaw=0), wait(3), dict(op='release'), wait(2)]
        for k in range(3):
            gx, gy = TOWNS[(3 * n + k) % len(TOWNS)]
            steps += [dict(op='crowd', gx=gx, gy=gy, s=7), dict(op='turn', s=8), wait(3)]
        for k in range(2):
            steps += [dict(op='crowd', cell=HALLS[(2 * n + k) % len(HALLS)], s=5), dict(op='turn', s=6)]
        steps += [dict(op='talk', mode='Interface', s=5), wait(1), dict(op='save', s=3), dict(op='load'), wait(5), dict(op='safe'),
                  dict(op='forget'), DOCK, wait(8), report(f'dock{n}')]
    return dict(steps=steps + [wait(20), report('end')])


def launcher(temp, seconds, pad=False):
    ps, py = STOCK(temp, seconds, pad)
    ps = go.display.replace(ps, RULE, 'if ($ObservationSeconds -gt 14000) {')
    return go.display.replace(ps, WHOLE, TAIL), py


def follow(target, stop):
    """Every line of the game's log once, in order: the game itself keeps only the newest two files."""
    seen, tmp, begun = 0, go.solo.HDD / 'tmp', time.time()
    with target.open('ab') as out:
        while not stop.wait(5):
            rows = {}
            for name in ('openmw-ps3-session.previous.log', 'openmw-ps3-session.part.log', 'openmw-ps3-session.log'):
                try:
                    if (tmp / name).stat().st_mtime >= begun:
                        for line in (tmp / name).read_bytes().split(b'\n'):
                            if found := SEQ.search(line):
                                rows[int(found[1])] = line.rstrip(b'\r')
                except OSError:
                    continue
            for number in sorted(n for n in rows if n > seen):
                out.write(rows[number] + b'\n')
                seen = number
            out.flush()


STOCK = go.launcher

if __name__ == '__main__':
    assert __debug__
    name, rest = sys.argv[1], sys.argv[2:]
    options = {}
    for key, kind in (('--loops', int), ('--hours', float)):
        if key in rest:
            at = rest.index(key)
            options[key] = kind(rest[at + 1])
            del rest[at:at + 2]
    loops, hours = options.get('--loops', 40), options.get('--hours', 2.2)
    plans.PLANS['soak'] = lambda: plan(loops)
    go.launcher = launcher
    cli = go.ArgumentParser()
    cli.add_argument('--link', required=True)
    cli.add_argument('--mask', type=int, default=7)
    cli.add_argument('--mods', default='536')
    cli.add_argument('--display', default='720p')
    cli.add_argument('--quality', default='Quality')
    cli.add_argument('--switch', action='append', default=[])
    cli.add_argument('--resolution', choices=('Off', 'On'), default='Off')
    args = cli.parse_args(rest)
    args.name, args.plan, args.limit, args.pad, args.stock_scripts = name, 'soak', round(hours * 3600), False, False
    stop = threading.Event()
    log = go.OUT / (name + '-session-full.log')
    assert not log.exists()
    thread = threading.Thread(target=follow, args=(log, stop), daemon=True)
    thread.start()
    try:
        code = go.run(args)
    finally:
        stop.set()
        thread.join(20)
        if (go.OUT / name).is_dir():
            log.replace(go.OUT / name / 'session-full.log')
    raise SystemExit(code)

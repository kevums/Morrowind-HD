"""When were large structures there? python -B claude/v537/scene/vivecmp.py RUN [RUN ...]

For every arrival of a `vivec` run: how long the arrival screen's loading took, and when each structure of 2,048 units or more
was loaded, in seconds after the picture came up (negative: behind the loading screen). For the flight: at which distance."""
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / 'v536/run/out'
EVENT = re.compile(r'us=(\d+) event=(\S+) phase=\S+ detail=(\S*) query=\d+ kernel=(\d+).*? a=(\d+) b=(\d+) c=(\d+) d=(\d+)')


def show(name):
    folder = OUT / name
    text = (folder / 'session.log').read_bytes().decode('latin1').replace('\0', '')
    events = [(int(us) / 1e6, e, detail, int(k) / 2**20, *map(int, n)) for us, e, detail, k, *n in EVENT.findall(text)]
    ready = [t for t, e, detail, *_ in events if e == 'exterior' and detail == 'exterior_ready']
    print(f'== {name}: {len(ready)} arrivals outdoors')
    for n, at in enumerate(ready):
        until = ready[n + 1] if n + 1 < len(ready) else events[-1][0]
        start = max([t for t, e, *_ in events if e == 'grid_complete' and t < at], default=at)
        print(f'arrival {n + 1}: loading outdoors {at - start:.2f} s')
        for t, e, detail, kernel, a, b, c, d in events:
            if e == 'exterior_large_resident' and start - 4 <= t < until - 4:
                print(f'   {t - at:+7.2f} s  {detail:20s} middle {a:5d} away, rank {b:5d}, {c:3d} ms, free {kernel:.1f} MiB'
                      + (', arrival' if d & 1 else '') + (', with collision' if d & 2 else '') + (', old projected path' if d & 4 else ''))
    kernel = [k for t, e, _, k, *_ in events if ready and t >= ready[0] and e == 'heartbeat']
    if kernel:
        print(f'free system memory in play: least {min(kernel):.1f}, last {kernel[-1]:.1f} MiB')


for name in sys.argv[1:]:
    show(name)

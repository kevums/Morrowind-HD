"""Steer the virtual gamepad of a running go.py --pad run and look at the screen:

  python -B claude/v536/run/live.py RUN "b=START@0.3 n@3" [PICTURE]     (segments as in padfeed.py; "-" sends nothing)
The picture goes to run/out/RUN/live/NN-PICTURE.jpg.
"""
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
NAMES = 'A B X Y LB RB LS RS BACK START UP DOWN LEFT RIGHT'.split()
run, sequence = sys.argv[1:3]
assert (HERE.parents[1] / 'rpcs3.lock').read_text().endswith('go.py ' + run), 'another run'
if sequence != '-':
    for segment in sequence.split():
        state, seconds = segment.rsplit('@', 1)
        assert 0 < float(seconds) < 60
        for one in state.split('/'):
            for item in ([] if one == 'n' else one.split(',')):
                name, value = item.split('=')
                assert set(value.split('+')) <= set(NAMES) if name == 'b' else name in ('lx', 'ly', 'rx', 'ry', 'l2', 'r2'), item
    live, done = HERE / 'live.txt', HERE / 'live.done'
    with live.open('a', newline='\n') as f:
        f.write(sequence + '\n')
    want, end = live.read_text().count('\n'), time.time() + 60 + sum(float(s.rsplit('@', 1)[1]) for s in sequence.split())
    while int(done.read_text() or 0) < want:
        assert time.time() < end, 'the pad helper did not play the line'
        time.sleep(0.1)
if len(sys.argv) > 3:
    sys.path.insert(0, str(HERE.parents[1] / 'soak'))
    import pad
    from soak_host import EMU, capture, game_window
    from PIL import Image
    out = HERE / 'out' / run / 'live'
    out.mkdir(parents=True, exist_ok=True)
    png = out / f'{len(list(out.glob("*.jpg"))) + 1:02d}-{sys.argv[3]}.png'
    capture(EMU, game_window(pad.pid()), png)
    with Image.open(png) as image:
        image.convert('RGB').save(png.with_suffix('.jpg'), quality=90)
    png.unlink()
    print(png.with_suffix('.jpg'))

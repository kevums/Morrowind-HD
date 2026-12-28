"""Pictures of a running plan: whenever the game prints '[P536] SHOT name', saves what the emulator shows.

  python -B claude/v536/run/shots.py claude/v536/run/out/NAME/shots [SECONDS]
beside (or before) go.py NAME; ends when the plan ends.

Not in a run whose frame times count: a picture stops the emulator for a moment.
"""
from pathlib import Path
import re
import sys
import time

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2] / 'soak')]
import mine
from soak_host import EMU, capture, game_window, open_shared_binary


def text():
    try:
        with open_shared_binary(EMU / 'log/TTY.log') as f:
            return f.read().replace(b'\0', b'').decode('utf-8', 'replace')
    except OSError:
        return ''


out = Path(sys.argv[1])
lock, log = Path(__file__).resolve().parents[2] / 'rpcs3.lock', EMU / 'log/TTY.log'
queue = Path(__file__).resolve().parents[1] / 'logs/queue.log'


def ended():
    return len(re.findall(rf'^\d+ {re.escape(out.parent.name)} \d+$', queue.read_text(), re.M))


before = ended()
while ended() == before:   # only this run, and only once its emulator has begun a new log; go.py may wait long for another project's emulator
    try:
        if lock.read_text().endswith('go.py ' + out.parent.name) and log.stat().st_mtime > lock.stat().st_mtime:
            break
    except OSError:
        pass
    time.sleep(1)
else:
    raise SystemExit('the run never started')
end = time.time() + float(sys.argv[2] if len(sys.argv) > 2 else 900)
out.mkdir(parents=True, exist_ok=True)   # not before: go.py refuses a run whose folder exists
seen, window = 0, None
while time.time() < end:
    now = text()
    names = re.findall(r'\[P536\] SHOT (\S+)', now)
    for name in names[seen:]:
        try:
            window = window or game_window(mine.pid())
            time.sleep(0.6)
            png = out / f'{seen + 1:02d}-{name}.png'
            how = capture(EMU, window, png)
            from PIL import Image
            with Image.open(png) as image:
                image.convert('RGB').save(png.with_suffix('.jpg'), quality=90)
            png.unlink()
            print(png.with_suffix('.jpg').name, how, flush=True)
        except (Exception, SystemExit) as error:
            print('no picture', name, repr(error), flush=True)
        seen += 1
    if re.search(r'\[P536\] (DONE|FAIL)', now):
        break
    time.sleep(0.25)

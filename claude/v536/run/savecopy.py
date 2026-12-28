"""Keeps a copy of the test save of every round while a soak runs (reads only; the emulator may delete the file at any time).

  python -B claude/v536/run/savecopy.py FOLDER [HOURS]      copies to out/FOLDER/HHMMSS.omwsave
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aim
import go

source = go.solo.HDD / 'game/OMWP00010/USRDIR/userdata/openmw/saves/kevy/P536_test.omwsave' if (go.solo.HDD / 'game').is_dir() else \
    go.solo.HDD / 'USRDIR/userdata/openmw/saves/kevy/P536_test.omwsave'
target = go.OUT / sys.argv[1]
target.mkdir(exist_ok=True)
end = time.time() + 3600 * float(sys.argv[2] if len(sys.argv) > 2 else 2)
lock = Path('claude/rpcs3.lock')
last, seen = None, (0, 0.0)
print('watching', source, flush=True)
while time.time() < end and lock.exists():
    time.sleep(1)
    try:
        s = source.stat()
    except OSError:
        continue
    now = (s.st_size, s.st_mtime)
    if now == last or now != seen or not s.st_size:        # already copied, or still being written
        seen = now
        continue
    try:
        with aim.shared(source) as f:
            data = f.read()
    except OSError as e:
        print('not readable', e, flush=True)
        continue
    if len(data) == s.st_size:
        out = target / (time.strftime('%H%M%S', time.localtime(s.st_mtime)) + '.omwsave')
        out.write_bytes(data)
        last = now
        print(out.name, len(data), flush=True)
print('end', flush=True)

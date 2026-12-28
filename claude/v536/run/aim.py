"""Play the pointer of a running go.py --pad run with eyes: find it in the picture, steer it onto a place, click.

  python -B claude/v536/run/aim.py RUN "COMMAND COMMAND ..."
    to:X,Y        steer the pointer with the left stick until its tip is there (within 7 x 6 pixels)
    pad:SEGMENTS  as in padfeed.py, segments joined by + ("b=A@0.3")       cross circle square triangle: that button for 0.25 s
    wait:S        shot:NAME (run/out/RUN/live/NN-NAME.jpg)       where    print where the pointer is
    to:X,Y,3      the same within 3 pixels, for a small button
    open:NAME     wait until the plan holds this window open (op hold)     closed    wait for the end of that step and print it
"""
from pathlib import Path
import re
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'soak'))
from PIL import Image

TEMPLATE = HERE / 'pointer-template.txt'
FAST = {}


def template():
    if not FAST:
        rows = [tuple(map(int, line.split())) for line in TEMPLATE.read_text().splitlines()]
        rows.sort(key=lambda r: -r[2])
        FAST['points'] = rows
    return FAST['points']


def find(image):
    """The tip of the pointer, or None. Compares the arrow's own pixels wherever its brightest and darkest ones fit."""
    points = template()
    small = image.convert('RGB').resize((1280, 720)) if image.size != (1280, 720) else image.convert('RGB')
    grey = small.convert('L').tobytes()
    order = sorted(points, key=lambda p: p[2])
    keys = [order[-1], order[0], order[-4], order[3], order[-8], order[8]]      # bright and dark in turn: few places in a picture have both
    ax, ay, _ = keys[0]
    step = [((py - ay) * 1280 + px - ax, v) for px, py, v in keys]
    n = len(grey) - 1280 * 24
    spots = range(1280 * 24, n)
    for o, v in step:
        low, high = max(0, v - 45), min(255, v + 45)
        spots = [i for i in spots if low <= grey[i + o] <= high]
    best, limit = (99e9, None), 26 * len(points)
    for i in spots:
        x, y = i % 1280 - ax, i // 1280 - ay
        if not (0 <= x < 1262 and 0 <= y < 698):
            continue
        cost, start = 0, y * 1280 + x
        for px, py, v in points:
            d = grey[start + py * 1280 + px] - v
            cost += d if d >= 0 else -d
            if cost > limit or cost > best[0]:
                break
        else:
            best = (cost, (x, y))
    return best[1]


def make_template(first, second):
    """From two pictures of the pointer on different grounds: ((file, x, y), (file, x, y)), rough tips."""
    a = Image.open(first[0]).convert('L')
    b = Image.open(second[0]).convert('L')
    best = None
    for dx in range(-3, 4):
        for dy in range(-3, 4):
            cost = sum(abs(a.getpixel((first[1] + c, first[2] + r)) - b.getpixel((second[1] + dx + c, second[2] + dy + r)))
                       for r in range(4, 20) for c in range(2, 14))
            if best is None or cost < best[0]:
                best = (cost, dx, dy)
    _, dx, dy = best
    rows = []
    for r in range(0, 26):
        for c in range(0, 20):
            u, v = a.getpixel((first[1] + c, first[2] + r)), b.getpixel((second[1] + dx + c, second[2] + dy + r))
            if abs(u - v) <= 14 and (u + v) / 2 > 45:
                rows.append(f'{c} {r} {(u + v) // 2}')
    TEMPLATE.write_text('\n'.join(rows) + '\n', newline='\n')
    return best, len(rows)


SEARCH = ('lx=-0.3,ly=0.3@0.1 lx=-0.5,ly=0.5@0.12 n@0.15', 'lx=0.6,ly=-0.8@0.35 n@0.15', 'lx=0.8,ly=0@0.4 n@0.15', 'lx=-0.8,ly=0.8@0.3 n@0.15', 'lx=0,ly=-0.8@0.4 n@0.15')


def shared(path):
    """RPCS3 holds its log open for deletion too: only who shares that as well may read it."""
    import ctypes
    import msvcrt
    import os
    create = ctypes.WinDLL('kernel32', use_last_error=True).CreateFileW
    create.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    create.restype = ctypes.c_void_p
    handle = create(str(path), 0x80000000, 7, None, 3, 0, None)
    if handle in (None, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_last_error(), str(path))
    return os.fdopen(msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY), 'rb')


class Player:
    def __init__(self, run):
        self.run = run
        assert (HERE.parents[1] / 'rpcs3.lock').read_text().endswith('go.py ' + run), 'another run'
        import pad
        from soak_host import EMU, capture, game_window
        self.take = lambda path: capture(EMU, game_window(pad.pid()), path)
        self.out = HERE / 'out' / run / 'live'
        self.out.mkdir(parents=True, exist_ok=True)
        self.speed = 1400.0

    def log(self, pattern, seconds):
        """Waits for the next line of the game's log that matches; the place reached is kept for the next call."""
        log = HERE.parents[2] / 'openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/portable/log/TTY.log'
        mark = self.out / 'offset.txt'
        end = time.time() + seconds
        while time.time() < end:
            at = int(mark.read_text()) if mark.exists() else 0
            try:
                with shared(log) as f:
                    f.seek(at)
                    data = f.read()
            except OSError:     # the launcher is still putting the emulator's folder in order
                time.sleep(1)
                continue
            found = re.search(pattern.encode(), data)
            if found:
                mark.write_text(str(at + found.end()))
                return found[0].decode('ascii', 'replace').strip()
            time.sleep(0.2)
        return f'nothing like {pattern} within {seconds} s'

    def play(self, sequence):
        live, done = HERE / 'live.txt', HERE / 'live.done'
        with live.open('a', newline='\n') as f:
            f.write(sequence + '\n')
        want = live.read_text().count('\n')
        end = time.time() + 30 + sum(float(s.rsplit('@', 1)[1]) for s in sequence.split())
        while int(done.read_text() or 0) < want:
            assert time.time() < end, 'the pad helper did not play the line'
            time.sleep(0.03)

    def picture(self):
        png = self.out / 'eye.png'
        self.take(png)
        with Image.open(png) as image:
            return image.convert('RGB').copy()

    def shot(self, name):
        path = self.out / f'{len(list(self.out.glob("*.jpg"))) + 1:02d}-{name}.jpg'
        self.picture().save(path, quality=90)
        return path

    def where(self):
        return find(self.picture())

    def to(self, x, y, near=5, tries=18):
        lost, at = 0, self.where()
        for _ in range(tries):
            if at is None:
                lost += 1
                if lost > len(SEARCH):
                    return None
                self.play(SEARCH[lost - 1])     # on the right or lower edge it cannot be seen, nor below RPCS3's own messages in the upper left corner
                at = self.where()
                continue
            dx, dy = x - at[0], y - at[1]
            if abs(dx) <= near and abs(dy) <= near:
                return at
            far = max(abs(dx), abs(dy))
            u = 0.8 if far > 300 else 0.45 if far > 60 else 0.24 if far > 12 or near > 4 else 0.13
            t = min(1.2, max(0.035 if near > 4 else 0.02, far / (self.speed * u)))
            sx, sy = dx / far * u, -dy / far * u
            self.play(f'lx={sx:.2f},ly={sy:.2f}@{t:.3f} n@0.12')
            now = self.where()
            if now and far > 60:
                moved = max(abs(now[0] - at[0]), abs(now[1] - at[1]))
                if moved > 15:
                    self.speed = min(2500, max(300, self.speed * (0.4 + 0.6 * moved / far)))
            at = now
        return at


BUTTONS = dict(cross='A', circle='B', square='X', triangle='Y')

if __name__ == '__main__':
    import msvcrt
    turn = open(HERE / 'aim.lock', 'a+')     # one hand at a time: a second call waits until the first has ended
    while True:
        try:
            turn.seek(0)
            msvcrt.locking(turn.fileno(), msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            time.sleep(0.2)
    player = Player(sys.argv[1])
    for command in sys.argv[2].split():
        name, _, value = command.partition(':')
        if name == 'to':
            print(command, '->', player.to(*map(int, value.split(','))), flush=True)
        elif name in BUTTONS:
            player.play(f'b={BUTTONS[name]}@0.25 n@0.1')
        elif name == 'pad':
            player.play(value.replace('+', ' '))
        elif name == 'wait':
            time.sleep(float(value))
        elif name == 'shot':
            print(player.shot(value))
        elif name == 'open':
            print(player.log(rf'HOLD {value} open [^\r\n]*', 240))
        elif name == 'closed':
            print(player.log(r'HOLD \S+ (closed|still)[^\r\n]*', 100))
        elif name == 'where':
            print('pointer', player.where())
        else:
            raise SystemExit('unknown: ' + command)

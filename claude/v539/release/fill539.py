"""Fills the open places of texts/Tests.draft.md from finished runs and saves it as texts/Tests.md. Says what is missing and then writes nothing.
The display settings may come after the hand-over (LATER): what has not run then stands under "Not tested".

  python -B claude/v539/release/fill539.py [--write]
"""
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
sys.path.insert(0, str(WORK / 'claude/v536/run'))
import rides

OUT = WORK / 'claude/v536/run/out'
REST = {
    'boarding539': 'Boarding and leaving the boat five times, all views',
    'loads539': 'Saving and loading at the helm, six times',
    'pack539': 'Your own pack with the DualShock 3: use, drop, favorite, carry, sort, pointer, the other tabs',
    'hand539': 'Your own pack and a chest with Move and Navigation',
    'twin539': '1080p 3D, frame packing (24 pictures a second), set up like the console',
    '1080p-539': '1080p',
    'ou-539': '1080p 3D, over-under',
    'sbs-539': '1080p 3D, side by side',
    'sbs720-539': '720p 3D, side by side',
    'packed720-539': '720p 3D, frame packing (30 pictures a second)',
}
LATER = ('twin539', '1080p-539', 'ou-539', 'sbs-539', 'sbs720-539', 'packed720-539')
LABELS = {'scroll-cross': ('scroll-open', 'Scroll'), 'book-cross': ('book-open', 'Book'), 'book-nav-cross': ('book-nav-open', 'Book'),
          'scroll-trigger': ('scroll-t-open', 'Scroll'), 'scroll-circle': ('scroll-t-open', 'Scroll'), 'own-cross': (None, None)}     # what must have been open before
missing, waiting = [], []


def log(name):
    place = OUT / name / 'run.json'
    if not place.exists():
        (waiting if name in LATER else missing).append(name)
        return None, '', ''
    run = json.loads(place.read_text(encoding='utf-8'))
    folder = WORK / 'openmw-ps3' / run['run']
    tty, session = ((folder / f).read_bytes().replace(b'\0', b'').replace(b'\r', b'').decode('utf-8', 'replace') for f in ('TTY.log', 'openmw-ps3-session.log'))
    if '[P536] DONE' not in tty or '[P536] FAIL' in tty:
        missing.append(name + ' (no DONE, or FAIL)')
    return run, tty, session


def takes(name):
    """In words what each press did in the scroll or the book."""
    _, tty, _ = log(name)
    seen = {label: (more, window) for label, more, window in re.findall(r'\[P536\] TAKEN (\S+) \S+ (yes|no) ui=(\S+) ', tty)}
    said = {('yes', 'nil'): 'taken, window closed', ('no', 'nil'): 'closed, not taken'}
    words = {label: said.get(what, 'nothing, still open') for label, what in seen.items()}
    # A window that stayed open stops the simulation, and with it the timer that opens the next thing: what follows is tried on the old window, and
    # when that is closed, everything laid since opens at once. So Circle is judged by the window being gone (gui=0) after the press.
    press = tty.partition('[P536] STEP 24 pad circle')[2].partition('[P536] TAKEN scroll-circle')[0]
    if re.search(r'event=move_menu_inject [^\n]*cancel_press=1.*?event=move_weapon_attach_context [^\n]* gui=0 ', press, re.S):
        words['scroll-circle'] = 'closed, not taken'
    return ['not tried' if before and seen.get(before, ('', ''))[1] != window else words.get(label, '?') for label, (before, window) in LABELS.items()]


def rest():
    lines = ['| What was done | Steps | Pictures | Copied draws compared | Different | Least free system memory, MiB |', '| --- | ---: | ---: | ---: | ---: | ---: |']
    for name, words in REST.items():
        run, tty, session = log(name)
        if not run:
            continue
        spu = OUT / name / 'openmw-claude-spu.txt'
        spu = spu.read_bytes().replace(b'\0', b'').decode('latin1') if spu.is_file() else ''
        left = [(int(a), int(b)) for a, b in re.findall(r'LEFT_COPY .*?checked_total=(\d+) mismatched_total=(\d+)', spu)] or [(0, 0)]
        free = [int(k) / 2**20 for k in re.findall(r'event=heartbeat .*?kernel=(\d+)', session)][1:]
        faults = [l for l in tty.split('\n') if rides.BAD.search(l) and 'glDisablei' not in l and 'no skeleton' not in l]
        if faults:
            missing.append(f'{name}: {len(faults)} problem lines, first: {faults[0][:160]}')
        lines.append(f"| {words} | {re.search(r'DONE steps=(\d+)', tty)[1]} | {len(re.findall(r'\[P536\] SHOT ', tty))} | {max(a for a, _ in left):,} "
                     f"| {max(b for _, b in left)} | {min(free):.1f} |")
    return '\n'.join(lines) + '\n\nNo fault in any of these logs.'


text = (HERE / 'texts/Tests.draft.md').read_text(encoding='utf-8')
print('switch file:', takes('readorig539'), takes('readorig2'))
print('5.39:', takes('readhand539'))
for i, words in enumerate(takes('readorig2'), 1):
    text = text.replace(f'<<A{i}>>', words)
text = text.replace('<<REGRESSION TABLE>>', rest())
text = text.replace('<<DISPLAYS>>', f"* These display settings with 5.39: {'; '.join(REST[n] for n in waiting)}. The program of 5.37 and 5.38 ran in all of them without a fault, and 5.39 draws with the same code.\n" if waiting else '')
for i, line in enumerate(text.split('\n')):
    if '<<' in line:
        missing.append(f'line {i + 1}: {line[:80]}')
log('drinkdpad539')
print('missing:', *(missing or ['nothing']), sep='\n  ')
print('later:', waiting)
if '--write' in sys.argv and not missing:
    (HERE / 'texts/Tests.md').write_text(text, encoding='utf-8', newline='\n')
    print('texts/Tests.md written')
else:
    a = text.index('## RPCS3: the rest of the game')
    print(text[a:a + 1500])

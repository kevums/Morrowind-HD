"""Writes the table of the display settings into texts/Tests.md (in place of <<DISPLAYS>>): python -B claude/v537/release/fill_displays.py [--write]
Only finished runs without a problem line get a row; anything else stops this."""
import json, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
ROWS = [('full-1080', '1080p'), ('full-ou', '1080p 3D, over-under'), ('full-sbs', '1080p 3D, side by side'), ('full-sbs720', '720p 3D, side by side'),
        ('split-q1', '720p 3D, over-under (the split-screen run)'), ('full-packed720', '720p 3D, frame packing (30 pictures a second)'),
        ('full-twin', '1080p 3D, frame packing (24 pictures a second), set up like the console')]
table = []; least = []
for name, label in ROWS:
    line = subprocess.run([sys.executable, '-B', str(HERE / 'displays.py'), name], capture_output=True, text=True, check=True, cwd=ROOT).stdout
    m = re.search(r'full537q\s+DONE steps=(\d+)\s+pictures\s+(\d+)\s+free\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+left eye compared (\d+) different (\d+)', line)
    assert m, line
    out = subprocess.run([sys.executable, '-B', str(ROOT / 'claude/v536/run/rides.py'), name], capture_output=True, cwd=ROOT).stdout.decode('latin1')
    assert re.search(r'problems\s+0\s', out), (name, out[-400:])
    pics = len(list((ROOT / 'claude/v536/run/out' / name / 'shots').glob('*.jpg')))
    table.append(f'| {label} | {m[1]} | {pics} | {int(m[6]):,} | {m[7]} | {float(m[4]):.1f} |'); least.append(float(m[4]))
text = '''The program and the mods of the package, both mods on, a virtual gamepad: on foot at the dock, aboard in two views, your own pack with the D-pad's selection and with the pointer, then a tavern with people. The renderer compares a sample of the draws it copies for the left eye with freshly made ones.

| Setting | Steps | Pictures looked at | Copied draws compared | Different | Least free system memory, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
''' + '\n'.join(table) + '''

* No fault in any of these logs. Plain 720p is the setting of all the other runs in this file.
* The 3D pictures are right in both eyes in the over-under and side by side settings. For frame packing the emulator shows only one eye. The other one has to be checked on the console.'''
print(text)
if '--write' in sys.argv:
    p = HERE / 'texts/Tests.md'; t = p.read_text(encoding='utf-8'); assert t.count('<<DISPLAYS>>') == 1
    n = p.with_name(p.name + '.new'); n.write_text(t.replace('<<DISPLAYS>>', text), encoding='utf-8', newline='\n'); os.replace(n, p); print('written')

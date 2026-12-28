"""Issue one bounded command to the repository's isolated virtual gamepad helper."""
import argparse
import json
import time
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('run')
p.add_argument('kind', choices=['axes', 'button', 'capture', 'finish'])
p.add_argument('value', nargs='?', default='')
p.add_argument('--ms', type=int, default=180)
p.add_argument('--note', required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[1]
directory = (root / 'artifacts/diagnostics' / a.run / 'commands').resolve(strict=True)
assert directory.is_relative_to(root / 'artifacts/diagnostics')
previous = sorted(directory.glob('[0-9][0-9][0-9][0-9].json'))
if previous:
    assert previous[-1].with_suffix('.done.json').exists(), 'Previous input still pending'
sequence = int(previous[-1].stem) + 1 if previous else 1
c = dict(sequence=sequence, kind=a.kind, note=a.note)
if a.kind in ('axes', 'button'):
    assert 50 <= a.ms <= 3000
    c['duration_ms'] = a.ms
if a.kind == 'axes':
    axes = [int(x) for x in a.value.split(',')]
    assert len(axes) == 4 and all(-32768 <= x <= 32767 for x in axes)
    c['axes'] = axes
elif a.kind == 'button':
    assert a.value in {'a', 'b', 'x', 'y', 'start', 'back', 'up', 'down',
        'left', 'right', 'lb', 'rb', 'ls', 'rs'}, 'Unsupported controller button'
    c['button'] = a.value
path = directory / f'{sequence:04}.json'
pending = path.with_suffix('.pending')
with pending.open('x') as stream:
    json.dump(c, stream)
# Publish only a complete command. The controller polls the final filename;
# exposing an empty file while json.dump runs can terminate the helper.
pending.rename(path)
deadline = time.monotonic() + 12
while not path.with_suffix('.done.json').exists():
    if time.monotonic() > deadline:
        raise TimeoutError('Controller did not acknowledge command')
    time.sleep(.1)
print(path.with_suffix('.done.json').read_text())

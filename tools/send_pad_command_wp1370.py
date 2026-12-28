#!/usr/bin/env python3
"""Queue one bounded external-pad action for the active WP1370 observation."""
import argparse
import json
from pathlib import Path
import re


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--commands', type=Path, required=True)
    parser.add_argument('--kind', choices=['button','axes','trigger','capture','finish'], required=True)
    parser.add_argument('--button')
    parser.add_argument('--axes', type=int, nargs=4)
    parser.add_argument('--trigger', choices=['left','right'])
    parser.add_argument('--ms', type=int, default=500)
    parser.add_argument('--note', required=True)
    args = parser.parse_args()
    directory = args.commands.resolve(strict=True)
    root = Path(__file__).resolve().parents[1]/'artifacts/diagnostics'
    assert directory.is_relative_to(root) and directory.name == 'commands'
    assert not (directory.parent/'helper.stop').exists()
    assert not (directory.parent/'observation.stop').exists()
    sequence = max([int(p.stem) for p in directory.glob('*.json')
                    if re.fullmatch(r'\d{4}',p.stem)], default=0)+1
    if sequence > 1:
        assert (directory/f'{sequence-1:04d}.done.json').is_file(), 'Previous input has not completed'
    command = dict(sequence=sequence, kind=args.kind, note=args.note)
    if args.kind in {'button','axes','trigger'}:
        assert 50 <= args.ms <= 3000
        command['duration_ms'] = args.ms
        if args.kind == 'button':
            assert args.button in {'a','b','x','y','start','back','up','down','left','right','lb','rb','ls','rs'}
            command['button'] = args.button
        elif args.kind == 'axes':
            assert args.axes and all(-32768 <= n <= 32767 for n in args.axes)
            command['axes'] = args.axes
        else:
            assert args.trigger
            command['trigger'] = args.trigger
    target = directory/f'{sequence:04d}.json'
    temporary = target.with_suffix('.tmp')
    with temporary.open('xb') as stream:
        stream.write((json.dumps(command,indent=2)+'\n').encode())
    temporary.rename(target)
    print(json.dumps(command))


if __name__ == '__main__':
    main()

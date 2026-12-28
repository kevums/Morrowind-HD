"""Link 5.35's exact recipe plus my own units (WSL). Codex's scripts and receipts are used as they are.

  python3 -B claude/v536/links/link536.py LABEL [--allocator DIR] [KIND:FOLDER ...]

KIND is game, renderer, scene or rsx; FOLDER holds native-build.json under artifacts/diagnostics. The new units chain
behind Codex's, in the order given. KIND animation puts FOLDER in the place of Codex's unit for animation.cpp, whose
kind of receipt cannot be chained. A unit whose receipt lists link_wraps gets these --wrap symbols too. The result must equal the control relink of 5.35 (repro535a) in everything except
the image itself and exactly the listed members. Output: DIAG/psreal-balmora-delivery-v513-split520-LABEL.
"""
from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2] / 'splitscreen/perf/lab'
sys.path.insert(0, str(LAB))
from tide535 import build as tide
from tide535.build import DIAG, PREFIX, digest, read

CONTROL = DIAG / (PREFIX + 'repro535a')
FLAGS = dict(game='--game-unit-receipt', renderer='--renderer-followup-receipt', scene='--scene-followup-receipt',
             rsx='--rsx-followup-receipt')
COMMANDS = dict(game=162, rsx=163)
ANIMATION = 'splitscreen-animation-strand534-a'
IMAGE = {'candidate_raw_sha256', 'candidate_linked_sha256', 'eboot_sha256', 'eboot_bytes', 'unwind_store',
         'allocator_object'}


class Linked(Exception):
    pass


def rows(folder, kind):
    """The members of one unit, each checked against the object on disk."""
    data = read(folder / 'native-build.json')
    if 'members' not in data:   # the older form with one 'target', which follows any unit that made its 'before'
        assert kind in ('game', 'scene') and Path(data['target']).name == data['object_path'] == data['member']
        members = [dict(member=data['member'], member_index=data['member_index'], object_path=data['object_path'],
                        before_sha256=data['control_object_sha256'], after_sha256=data['candidate_object_sha256'])]
    else:
        members = data['members']
    assert members and not data.get('diagnostic_only') and not data.get('diagnostic')
    for row in members:
        if kind in COMMANDS:
            assert row.get('command_index', data.get('command_index')) == COMMANDS[kind]
        assert digest(folder / row['object_path']) == row['after_sha256'] != row['before_sha256']
    return members


def wraps(units):
    found = [symbol for _, folder in units for symbol in read(folder / 'native-build.json').get('link_wraps', [])]
    assert len(found) == len(set(found)), found
    return found


def expected(units):
    """5.35's link record with my units applied by hand."""
    want = deepcopy(read(CONTROL / 'result.json'))
    want['allocator_extra_wraps'] = want['allocator_extra_wraps'] + wraps(units)
    base, = {read(DIAG / 'splitscreen-game-535-tide-a/native-build.json').get('parent_identity_sha256')}
    for kind, folder in units:
        stamp = digest(folder / 'native-build.json')
        if kind == 'animation':
            old, data = read(DIAG / ANIMATION / 'native-build.json'), read(folder / 'native-build.json')
            fresh = {'source_sha256', 'candidate_object_sha256'}
            assert old.keys() == data.keys() and {k for k in old if old[k] != data[k]} == fresh, data
            assert digest(folder / data['object_path']) == data['candidate_object_sha256']
            place = want['game_unit_receipts'].index(digest(DIAG / ANIMATION / 'native-build.json'))
            want['game_unit_receipts'][place] = stamp
            row, = [r for r in want['game_member_changes'] if r['index'] == 2]
            assert row['name'] == data['member'] and row['after'] == old['candidate_object_sha256']
            row['after'] = data['candidate_object_sha256']
            continue
        new = rows(folder, kind)
        if kind == 'game':
            data = read(folder / 'native-build.json')
            assert ('members' not in data or data.get('parent_receipt_sha256') in want['game_unit_receipts']
                    or base and data.get('parent_identity_sha256') == base), (folder.name, 'names no parent in the chain')
            want['game_unit_receipts'].append(stamp)
            members = {row['index']: row for row in want['game_member_changes']}
            for row in new:
                i, before, after = row['member_index'], row['before_sha256'], row['after_sha256']
                if i in members:
                    assert members[i]['after'] == before and members[i]['name'] == row['member'], (i, members[i])
                    members[i]['after'] = after
                    want['game_followup_changes'].append(dict(index=i, member=row['member'], before=before, after=after))
                else:
                    members[i] = dict(index=i, name=row['member'], before=before, after=after)
            want['game_member_changes'] = [members[i] for i in sorted(members)]
        elif kind in ('renderer', 'rsx'):
            entry = dict(receipt_sha256=stamp, changes=[
                dict(index=row['member_index'], name=row['member'], before=row['before_sha256'],
                     after=row['after_sha256']) for row in new])
            if kind == 'rsx':
                entry['diagnostic_only'] = False
            want[kind + '_followups'].append(entry)
        else:
            want['scene_followup_receipts'].append(stamp)
            change, = want['scene_changes']
            row, = new
            assert change['after'] == row['before_sha256'], (change, row)
            place, = [r for r in want['game_member_changes'] if r['index'] == 233]   # the record lists the scene twice
            assert place == change == dict(index=233, name=row['member'], before=change['before'], after=row['before_sha256'])
            change['after'] = place['after'] = row['after_sha256']
    return want


def check(label, units, allocator):
    target = DIAG / (PREFIX + label)
    want, new = expected(units), read(target / 'result.json')
    differ = {k for k in want.keys() | new.keys() if want.get(k) != new.get(k)}
    for key in sorted(differ - IMAGE):
        print('UNEXPECTED', key, '\n  want', json.dumps(want.get(key))[-600:], '\n  new ', json.dumps(new.get(key))[-600:])
    assert differ <= IMAGE, differ - IMAGE
    objects = [allocator / 'LargeBufferAllocator.cpp.obj'] if allocator else []
    assert new['allocator_object']['sha256'] == (digest(objects[0]) if objects else want['allocator_object']['sha256'])
    assert new['eboot_sha256'] == digest(target / 'EBOOT.BIN')
    assert new['unwind_store']['file_sha256'] == digest(target / 'eh-tables.bin')
    print('Verified', label, 'ELF', new['candidate_raw_sha256'][:16], 'EBOOT', new['eboot_sha256'][:16],
          new['eboot_bytes'], 'bytes; units', [f'{k}:{f.name}' for k, f in units],
          'allocator', allocator.name if allocator else 'as 5.35', flush=True)


def link(label, units, allocator):
    assert re.fullmatch('[a-z0-9]+', label)
    target = DIAG / (PREFIX + label)
    if target.is_dir() and not any(target.iterdir()):
        target.rmdir()   # left by a link that its own tool refused
    assert not target.exists(), target
    expected(units)   # the chain must fit before two minutes are spent on it
    with tide.selection(DIAG / 'splitscreen-game-535-tide-a') as linker:
        stock = linker.subprocess.run

        def run(command, **options):
            assert command[0] == 'bash' and command[2] == target.name, command
            script = Path(command[1])
            text = script.read_text().rstrip('\n')
            assert text.endswith('/native-build.json') and 'splitscreen-game-535-tide-a' in text.splitlines()[-1]
            for kind, folder in units:
                if kind == 'animation':
                    assert text.count(f'/{ANIMATION}/native-build.json') + text.count(f'={ANIMATION}/native-build.json') == 1
                    text = text.replace(f'{ANIMATION}/native-build.json', f'{folder.name}/native-build.json')
                    continue
                text += f' \\\n  --unit={FLAGS[kind]}={folder.name}/native-build.json'
            if allocator:
                slot, = re.findall(r'--allocator "([^"]+)"', text)
                stock_meta = read(Path(slot) / 'allocator-build.json')
                meta = read(allocator / 'allocator-build.json')
                assert digest(allocator / 'LargeBufferAllocator.cpp.obj') == meta['candidate_object_sha256']
                assert 'unwind_store' in meta
                meta['extra_wraps'] = meta['extra_wraps'] + linker.WRAPS
                assert set(stock_meta['extra_wraps']) <= set(meta['extra_wraps'])
                # Both files are Codex's private copies in the temporary build folder. His later steps (the linker
                # script without the unused service table, the image checks) expect them at these places.
                assert Path(slot) == script.parent / 'allocator' and stock_meta['unwind_store'] == meta['unwind_store']
                shutil.copyfile(allocator / 'LargeBufferAllocator.cpp.obj', Path(slot) / 'LargeBufferAllocator.cpp.obj')
                (Path(slot) / 'allocator-build.json').write_text(json.dumps(meta, indent=2) + '\n')
            if wraps(units):
                slot, = re.findall(r'--allocator "([^"]+)"', text)
                assert Path(slot) == script.parent / 'allocator'
                file = Path(slot) / 'allocator-build.json'
                meta = read(file)
                assert not set(wraps(units)) & set(meta['extra_wraps'])
                meta['extra_wraps'] += wraps(units)
                file.write_text(json.dumps(meta, indent=2) + '\n')
            script.write_text(text + '\n')
            stock(command, **options)
            raise Linked

        with patch.object(linker.subprocess, 'run', run):
            try:
                linker.link(label)
            except Linked:
                pass
            else:
                raise AssertionError('the link step was not reached')


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('label')
    cli.add_argument('units', nargs='*')
    cli.add_argument('--allocator', type=Path)
    cli.add_argument('--check', action='store_true', help='only compare an existing link with its record')
    args = cli.parse_intermixed_args()
    units = []
    for item in args.units:
        kind, name = item.split(':')
        assert (kind in FLAGS or kind == 'animation') and (DIAG / name / 'native-build.json').is_file(), item
        units.append((kind, DIAG / name))
    allocator = args.allocator.resolve() if args.allocator else None
    if not args.check:
        link(args.label, units, allocator)
    check(args.label, units, allocator)


if __name__ == '__main__':
    assert __debug__
    main()

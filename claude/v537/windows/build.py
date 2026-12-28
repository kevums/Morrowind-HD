"""Member 56 (windowmanagerimp.cpp) for 5.37: companion sharing in the mod's windows, Circle for prompts, Close as Circle.

    python3 -B claude/v537/windows/build.py SUFFIX [--publish]          (WSL, about 2 minutes; e.g. v537-a)

Takes the place of claude-windows-v536-a (same object before, same parent) and holds its change too; that unit's text must
give its object first. Belongs to claude-hidden-list-v536-a (member 106). Switch file: config/companion-window-original.
"""
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'v536/hidden'), str(HERE.parents[1] / 'v536/build')]
import control106
import trees
sys.path.insert(0, str(HERE))
sys.modules.pop('edits', None)
import edits

BEFORE = '43e1c5e578eb0cf1c3ead8cb5cb33ab991eab791f60dc94a130491f44aeb005c'     # 5.35
CONTROL = '81778a8bf1384692b024c8cd7ae992473ee00bcbdab31e857fce207261fbf54f'    # 5.36
OLD = trees.DIAG / 'claude-windows-v536-a'
UP = trees.ROOT / 'upstream/openmw/apps/openmw/mwgui'


def lf(path):
    return path.read_bytes().replace(b'\r\n', b'\n').decode()


def main(suffix, keep):
    name = 'claude-windows-' + suffix
    out = trees.DIAG / name
    assert not (keep and out.exists()), out
    folder, target, flags, env = control106.place()
    head, source = target.with_suffix('.hpp'), target.parent / 'windowmanagerimp.cpp'
    old, header = lf(OLD / 'windowmanagerimp.cpp'), lf(OLD / 'itemview.hpp')
    new = edits.windows(old)
    try:
        head.write_text(header, newline='\n')
        source.write_text(old, newline='\n')
        got = trees.compile_one(folder, flags, env, source, folder / 'windows.obj')
        assert got == CONTROL, ('the object of 5.36', got)
        print('the object of 5.36 comes back', flush=True)
        source.write_text(new, newline='\n')
        after = trees.compile_one(folder, flags, env, source, folder / 'windows.obj')
        print('new', after, flush=True)
        if not keep:
            return
        pending = trees.DIAG / ('.' + name)
        assert not pending.exists(), pending
        pending.mkdir()
        member = 'windowmanagerimp.cpp.obj'
        shutil.copyfile(folder / 'windows.obj', pending / member)
        texts = {'windowmanagerimp.cpp': new, 'itemview.hpp': header}
        for file, text in texts.items():
            (pending / file).write_text(text, newline='\n')
        parent = trees.DIAG / 'splitscreen-game-535-tide-a/native-build.json'
        row = dict(command_index=162, member=member, member_index=56, object_path=member, before_sha256=BEFORE, after_sha256=after)
        receipt = dict(command_index=162, parent_receipt_sha256=trees.digest(parent), members=[row], control_reproduced=CONTROL,
                       sources={f: sha256(t.encode()).hexdigest() for f, t in texts.items()},
                       description=__doc__.split('\n')[0], linked=False)
        (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
        pending.rename(out)
        print('built', name, after, flush=True)
    finally:                                        # the tree goes on serving member 56 with the plain texts
        head.write_text(lf(UP / 'itemview.hpp'), newline='\n')
        source.write_text(lf(trees.DIAG / 'splitscreen-game-534-select-a/windowmanagerimp.cpp'), newline='\n')


if __name__ == '__main__':
    main(sys.argv[1], '--publish' in sys.argv)

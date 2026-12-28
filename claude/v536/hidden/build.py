"""Item lists nobody can see keep no widgets (v5.36): game members 106 (itemview.cpp) and 56 (windowmanagerimp.cpp).

    python3 -B claude/v536/hidden/build.py SUFFIX          (WSL, about 3 minutes; e.g. v536-a)

Member 106 was never replaced before and its compile was not recorded: the flags of corebindings.cpp (member 183) give the
shipped object byte for byte. Member 56 starts from the text of 5.35 (Codex's splitscreen-game-534-select-a), which must
give 5.35's object first. The two units belong together. Switch file: config/hidden-lists-built (the way it was).
"""
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import control106
import edits
import trees                                        # control106 put its folder on the path

IDENTITY = '065d588319ac236faea8ef504dfa6e1690eadf63e63b3c7cd246ede2bca81d1f'
BEFORE56 = '43e1c5e578eb0cf1c3ead8cb5cb33ab991eab791f60dc94a130491f44aeb005c'
TEXT56 = trees.DIAG / 'splitscreen-game-534-select-a/windowmanagerimp.cpp'
UP = trees.ROOT / 'upstream/openmw/apps/openmw/mwgui'


def lf(path):
    return path.read_bytes().replace(b'\r\n', b'\n').decode()


def publish(name, index, member, before, after, obj, texts, parent):
    out = trees.DIAG / name
    assert not out.exists(), out
    pending = trees.DIAG / ('.' + name)
    shutil.rmtree(pending, ignore_errors=True)
    pending.mkdir()
    shutil.copyfile(obj, pending / member)
    for file, text in texts.items():
        (pending / file).write_text(text, newline='\n')
    row = dict(command_index=162, member=member, member_index=index, object_path=member, before_sha256=before, after_sha256=after)
    receipt = dict(command_index=162, **parent, members=[row], control_reproduced=before,
                   sources={f: sha256(t.encode()).hexdigest() for f, t in texts.items()},
                   description=__doc__.split('\n')[0], linked=False)
    (pending / 'native-build.json').write_text(json.dumps(receipt, indent=2) + '\n')
    pending.rename(out)
    print('built', name, after, flush=True)


def main(suffix):
    shipped = control106.shipped(106, 'itemview.cpp.obj')
    folder, target, flags56, env = control106.place()
    flags106 = [f.replace('tree-183', 'tree-56') for f in trees.tree(183)[2]]
    flags106 += ['-idirafter', str(control106.UP), '-idirafter', control106.MYGUI]
    head = target.with_suffix('.hpp')
    source = target.parent / 'windowmanagerimp.cpp'
    plain = {n: lf(UP / n) for n in ('itemview.cpp', 'itemview.hpp')}
    try:
        for path, text in ((target, plain['itemview.cpp']), (head, plain['itemview.hpp'])):
            path.unlink(missing_ok=True)
            path.write_text(text, newline='\n')
        got = trees.compile_one(folder, flags106, env, target, folder / 'itemview.obj')
        assert got == shipped, ('member 106', got, shipped)
        old = lf(TEXT56)
        source.write_text(old, newline='\n')
        got = trees.compile_one(folder, flags56, env, source, folder / 'windows.obj')
        assert got == BEFORE56, ('member 56', got, BEFORE56)
        print('both shipped objects come back', flush=True)

        texts = {'itemview.cpp': edits.view(plain['itemview.cpp']), 'itemview.hpp': edits.header(plain['itemview.hpp'])}
        for path in (target, head):
            path.write_text(texts[path.name], newline='\n')
        after = trees.compile_one(folder, flags106, env, target, folder / 'itemview.obj')
        new = edits.windows(old)
        source.write_text(new, newline='\n')
        after56 = trees.compile_one(folder, flags56, env, source, folder / 'windows.obj')
        publish('claude-hidden-list-' + suffix, 106, 'itemview.cpp.obj', shipped, after, folder / 'itemview.obj', texts,
                dict(parent_identity_sha256=IDENTITY))
        parent = trees.DIAG / 'splitscreen-game-535-tide-a/native-build.json'
        publish('claude-windows-' + suffix, 56, 'windowmanagerimp.cpp.obj', BEFORE56, after56, folder / 'windows.obj',
                {'windowmanagerimp.cpp': new, 'itemview.hpp': texts['itemview.hpp']},
                dict(parent_receipt_sha256=trees.digest(parent)))
    finally:                                        # the tree goes on serving member 56 with the plain header
        for path, text in ((target, plain['itemview.cpp']), (head, plain['itemview.hpp'])):
            path.write_text(text, newline='\n')


if __name__ == '__main__':
    main(sys.argv[1])

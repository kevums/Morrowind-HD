"""Game member 44 (inputmanagerimp.cpp) after claude-helm-v536-a: claude-wand-manager-v537-a plus the pad's pointer beside a wand (WSL).

    python3 -B claude/v537/pointer/build44.py NAME        needs claude-pad-pointer-v537-* (member 42) in the link
"""
import importlib.util
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'v536/build'))
import trees


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


wand = load('wand_edits', HERE.parent / 'input/edits.py')
pointer = load('pointer_edits', HERE / 'edits.py')
PARENT = 'claude-helm-v536-a'
BEFORE = 'fb80622b0d29d27d7ac0ca2a06a466f83227d29b90748ebc0a56ad8df0590159'

if __name__ == '__main__':
    base = trees.DIAG / PARENT / 'inputmanagerimp.cpp'
    text = wand.manager(base.read_text(encoding='utf-8').replace('\r\n', '\n'))
    assert text == (trees.DIAG / 'claude-wand-manager-v537-a/inputmanagerimp.cpp').read_text(encoding='utf-8').replace('\r\n', '\n')
    folder = trees.tree(44)[0]
    target = folder / 'platform/ps3/input'
    assert target.is_dir(), target
    shutil.copyfile(pointer.HEADER, target / pointer.HEADER.name)
    trees.candidate(44, pointer.manager(text), sys.argv[1], BEFORE,
                    "The wand's Square, Triangle and Select in the scripts' windows; a pad beside the wand may have the pointer",
                    headers=[wand.LOGIC, HERE.parent / 'input/edits.py', pointer.HEADER, HERE / 'edits.py', Path(__file__).resolve(), base], parent=PARENT)

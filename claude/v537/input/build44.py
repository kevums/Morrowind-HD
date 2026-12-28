"""Game member 44 (inputmanagerimp.cpp) after claude-helm-v536-a: the wand's Square, Triangle and Select (WSL).

    python3 -B claude/v537/input/build44.py NAME        needs claude-wand-runtime-v537-* and claude-windows-v537-c in the link
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / 'v536/build')]
import trees
sys.path.insert(0, str(HERE))
sys.modules.pop('edits', None)
import edits

PARENT = 'claude-helm-v536-a'
BEFORE = 'fb80622b0d29d27d7ac0ca2a06a466f83227d29b90748ebc0a56ad8df0590159'

if __name__ == '__main__':
    base = trees.DIAG / PARENT / 'inputmanagerimp.cpp'
    text = edits.manager(base.read_text(encoding='utf-8').replace('\r\n', '\n'))
    trees.candidate(44, text, sys.argv[1], BEFORE, "The wand's Square, Triangle and Select in the scripts' windows",
                    headers=[edits.LOGIC, HERE / 'edits.py', Path(__file__).resolve(), base], parent=PARENT)

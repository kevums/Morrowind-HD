"""Game member 44 (inputmanagerimp.cpp): 5.35's exact source plus the off switch of the boat's motion look (WSL).

    python3 -B claude/v536/helm/build44.py NAME

No GEM call is added or moved: the packet between the input pump and the boat script is one atomic number, and the deltas
come from rates the pump already has. Member 183 needs the same header (boat/build183.py takes it from here).
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'build')]
import edits
import trees

BASE = trees.DIAG / 'splitscreen-game-535-tide-a/inputmanagerimp.cpp'
BEFORE = '655805b5c69569731ebfa46da847824eabaee76127d1077f42e6670192650e36'

if __name__ == '__main__':
    text = edits.control(BASE.read_text(encoding='utf-8').replace('\r\n', '\n'))
    trees.candidate(44, text, sys.argv[1], BEFORE, "Off switch config/helm-look-original for the pilot's motion look",
                    headers=[edits.HEADER, HERE / 'edits.py', Path(__file__).resolve(), BASE])

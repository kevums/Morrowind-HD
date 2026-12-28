"""Component 28, components/vfs/manager.cpp: the list of all game files in a fifth of its memory (v5.37, 2026-12-22).

    python3 -B claude/v537/files/build28.py NAME          (WSL, about 1 minute)

VFS::Manager keeps every path of the archives and folders (21,504 on the emulator's fixture) in a std::map: a tree node and a
string each, about 2.5 MiB. The new form (FileIndex.hpp) holds them sorted one after the other, without what a path shares with
the one before it, and a 32-bit pointer each. The class and its header stay as they are; mIndex is empty while the compact list
is in use. Whoever walks through a folder gets a small map of just that part, which stays, because scripts may keep the iterator.
Switch file USRDIR/config/file-map-original: the map as before.

Host test: files/test.sh (the real names, 200 random lists; every answer of both forms equal).
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / 'claude/v536/build'), str(HERE)]
import component
import edit

if __name__ == '__main__':
    source = (component.UPSTREAM / 'components/vfs/manager.cpp').read_text()
    component.candidate('vfs/manager.cpp', edit.text(source), sys.argv[1], __doc__.splitlines()[0], headers=[HERE / 'FileIndex.hpp'])

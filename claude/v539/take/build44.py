"""Game member 44 (inputmanagerimp.cpp) after claude-helm-v536-a: claude-wand-manager-v537-e plus the wand's Cross in a scroll or a book (WSL).

    python3 -B claude/v539/take/build44.py NAME        needs claude-pad-pointer-v539-* (member 42) in the link
"""
import importlib.util
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'v537/pointer'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    take, build = load('take_edits', HERE / 'edits.py'), load('build44_537', OLD / 'build44.py')
    trees, wand, pointer = build.trees, build.wand, build.pointer
    base = trees.DIAG / build.PARENT / 'inputmanagerimp.cpp'
    text = pointer.manager(wand.manager(base.read_text(encoding='utf-8').replace('\r\n', '\n')))
    assert text == (trees.DIAG / 'claude-wand-manager-v537-e/inputmanagerimp.cpp').read_text(encoding='utf-8').replace('\r\n', '\n')
    folder = trees.tree(44)[0]
    shutil.copyfile(pointer.HEADER, folder / 'platform/ps3/input' / pointer.HEADER.name)
    trees.candidate(44, take.manager(text), sys.argv[1], build.BEFORE,
                    "The wand's Square, Triangle and Select in the scripts' windows; a pad beside the wand may have the pointer; " + take.NOTE,
                    headers=[wand.LOGIC, OLD.parent / 'input/edits.py', pointer.HEADER, OLD / 'edits.py', HERE / 'edits.py', Path(__file__).resolve(), base],
                    parent=build.PARENT)

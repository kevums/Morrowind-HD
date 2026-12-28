"""Game member 42 (controllermanager.cpp) after psreal-street-controller-v500: claude-pad-pointer-v537-c plus Cross in a scroll or a book (WSL).

    python3 -B claude/v539/take/build42.py NAME
"""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parents[1] / 'v537/pointer'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    take, pointer = load('take_edits', HERE / 'edits.py'), load('pointer_edits', OLD / 'edits.py')
    build = load('build42_537', OLD / 'build42.py')
    released = (build.DIAG / 'claude-pad-pointer-v537-c/controllermanager.cpp').read_bytes().decode()
    before = pointer.controller

    def controller(text):
        text = before(text)
        assert text == released, 'the released text'
        return take.controller(text)

    pointer.controller = controller
    pointer.NOTE += '. ' + take.NOTE
    sys.modules['edits'] = pointer
    build.candidate(sys.argv[1])

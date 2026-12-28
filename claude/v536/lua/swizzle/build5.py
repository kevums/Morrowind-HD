"""components/lua/utilpackage.cpp (libcomponents.a member 5) without the registered swizzles (WSL only).

  python3 -B claude/v536/lua/swizzle/build5.py NAME        compile and publish DIAG/NAME
  python3 -B claude/v536/lua/swizzle/build5.py --source    only print the new source

The unmodified file must give the shipped object first (build/component.py).
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'build'))
import component

PATH = 'lua/utilpackage.cpp'


def source():
    text = (component.UPSTREAM / 'components' / PATH).read_text(encoding='utf-8').replace('\r\n', '\n')
    start = text.index('        // Creates bindings for all possible permutations')
    end = text.index('        template <typename T>\n        void addVectorMethods(')
    assert text.count('addSwizzleFields(') == 2
    return text[:start] + (HERE / 'swizzle.inc').read_text(encoding='utf-8') + '\n' + text[end:]


if __name__ == '__main__':
    if sys.argv[1] == '--source':
        sys.stdout.write(source())
    else:
        component.candidate(PATH, source(), sys.argv[1], size=True, headers=[HERE / 'swizzle.inc', Path(__file__).resolve()],
                            note='v.xy and the other multi-letter vector fields are worked out on demand')

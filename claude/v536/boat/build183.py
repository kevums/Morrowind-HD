"""Game member 183 (corebindings.cpp): 5.35's exact source plus the hull scope (WSL).
Usage: python3 -B build183.py NAME [DEFINE...]"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'build'), str(HERE.parent / 'helm')]
import edits as helm
import trees

BASE = trees.DIAG / 'splitscreen-game-535-tide-a/corebindings.cpp'
BASE_SHA = None
BEFORE = 'eb6559109a6f4f5a1bb0c5f8fbc1568daf2ed6cd37cc0a10da8263ddc078e09b'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


LUA = HERE.parent / 'lua'


def source():
    text = helm.header(BASE.read_text(encoding='utf-8').replace('\r\n', '\n'))
    anchor = 'namespace MWLua\n{\n    static sol::table initContentFilesBindings('
    parts = [(HERE / name).read_text(encoding='utf-8') for name in ('engine.inc', 'oar/oars.inc')]
    text = once(text, anchor, ''.join(parts) + anchor)
    help_line = '            // Help the ordinary incremental collector after a moving hull\n'
    text = once(text, help_line, '            addHullScope536(api);\n            addOars536(api);\n' + help_line)
    first = '        api["ps3Inventory"] = []() -> int { return openmwPs3InventorySample(); };\n'
    text = once(text, first, '        if (openmwPs3MemoryMark)\n'
                '            api["ps3Mark"] = [](const std::string& text) { openmwPs3MemoryMark(text.c_str()); };\n' + first)
    # Lua's internal headers define short macro names, so this part comes last.
    return text.rstrip('\n') + '\n' + (LUA / 'share.inc').read_text(encoding='utf-8')


if __name__ == '__main__':
    name, *defines = sys.argv[1:]
    trees.candidate(183, source(), name, BEFORE,
                    'Boat collision segments against a set of nearby triangles (hull-scope-off, hull-verify); '
                    'wet part of the oar blades (oar-native-off); script code shared between scripts (lua-share-off); 5.34 boat input routing (helm-look-original)',
                    headers=[HERE / 'HullScope.hpp', HERE / 'engine.inc', HERE / 'oar/OarRig.hpp', HERE / 'oar/oars.inc',
                             LUA / 'SharedCode.hpp', LUA / 'share.inc', helm.HEADER, Path(__file__).resolve(), BASE], defines=defines,
                    wraps=('luaL_loadbufferx', 'lua_dump'))

"""Game member 183 (corebindings.cpp) for v5.37: 5.36's unit plus one function object per type member (WSL).

    python3 -B claude/v537/lua/build183.py NAME

It takes the place of claude-hull-v536-i in a link (same `before`). Host test: claude/v537/lua/test.sh."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BOAT = HERE.parents[1] / 'v536/boat'
sys.path.insert(0, str(BOAT))
import build183 as base
import trees

if __name__ == '__main__':
    text = base.source().rstrip('\n') + '\n' + (HERE / 'functions.inc').read_text(encoding='utf-8')
    trees.candidate(183, text, sys.argv[1], base.BEFORE,
                    '5.36 unit claude-hull-v536-i plus one C function object per type member instead of one per metatable (lua-functions-apart)',
                    headers=[BOAT / 'HullScope.hpp', BOAT / 'engine.inc', BOAT / 'oar/OarRig.hpp', BOAT / 'oar/oars.inc', base.LUA / 'SharedCode.hpp',
                             base.LUA / 'share.inc', base.helm.HEADER, BOAT / 'build183.py', base.BASE, HERE / 'SharedFunctions.hpp',
                             HERE / 'functions.inc', Path(__file__).resolve()],
                    wraps=('luaL_loadbufferx', 'lua_dump', 'lua_pushcclosure'))

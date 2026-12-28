"""The check points of every boat as the mod's scripts hand them to the engine, for dense.cpp: python -B points.py OUT_FOLDER"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'lua')]
import test as solver   # noqa: E402


def points():
    from wake.test import lua51
    text = solver.program('cull', 1, 1000)
    cases = solver.once(solver.once((HERE.parent / 'lua/cases.lua').read_text(), '-- SEED', '1'), '-- RAYS', '1000')
    text = text.replace(cases, '''
local out={}
for _,m in ipairs(models) do
    local seen
    local original=core.ps3HullSweep
    candidate.configure(m)
    dump=nil
    case,trace,calls,singles,hitAt='clear',{},0,0,nil
    candidate.check(pose(0,0,42,0),pose(1,2,42,0),boat)
    assert(dump,'no sweep for '..m.id)
    out[#out+1]=m.id..' '..dump
end
return table.concat(out,'\\n')
''')
    head = "    function core.ps3HullSweep(v,n)\n        assert(n>=0 and #v<=3072 and (#v-3*n)%6==0)\n"
    text = solver.once(text, head, head +
                       "        local t={};for i=1,#v do t[i]=string.format('%.17g',v[i]) end;lastDump=n..' '..table.concat(t,' ')\n")
    text = text.replace("            assert(t==token and t>0,'stale token')\n            assert(first>=1",
                        "            dump=lastDump\n            assert(t==token and t>0,'stale token')\n            assert(first>=1")
    api = lua51()
    state = api.luaL_newstate()
    api.luaL_openlibs(state)
    source = text.encode()
    err = api.luaL_loadbuffer(state, source, len(source), b'points') or api.lua_pcall(state, 0, 1, 0)
    message = api.lua_tolstring(state, -1, None).decode()
    assert not err, message[:600]
    return {line.split(' ')[0]: line.split(' ')[1:] for line in message.splitlines()}


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True)
    for name, values in points().items():
        print(name, 'perimeter', values[0], 'values', len(values) - 1, 'segments', int(values[0]) + (len(values) - 1 - 3 * int(values[0])) // 6)
        (out / (name + '.txt')).write_text(' '.join(values) + '\n', newline='\n')

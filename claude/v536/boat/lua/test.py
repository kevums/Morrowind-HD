"""5.35's solver against 5.36's in the same worlds: every response equal, every ray too where all are cast.
Usage: python -B claude/v536/boat/lua/test.py [rays per seed] [seeds]   (Windows Python, from any folder)"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3]
LAB = WORK / 'splitscreen/perf/lab'
sys.path[:0] = [str(LAB), str(LAB / 'refresh/mods')]
BOAT = 'USRDIR/userdata/openmw/watercraft/content/'
SCRIPTS = BOAT + 'scripts/Watercraft/'
BASE = WORK / 'claude/v536/work/stage535'
FILES = WORK / 'claude/v536/mods/files'
CONTROL = 'c39a8412061c55b42a14a53a1e5404f5a9d19c53631b23904395234e24f04951'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old)
    return text.replace(old, new)


def shipped(name):
    return (BASE / name).read_bytes().decode().replace('\r\n', '\n')


def edited(name):
    path = FILES / name
    return path.read_bytes().decode().replace('\r\n', '\n') if path.exists() else shipped(name)


MUTANTS = {   # each must be noticed
    'order': ("if a then\n            local b=hull[index%#hull+1]", "if a then\n            local b=hull[index]"),
    'slice': ("index=index-#hull\n", "index=index-#hull+(#layers>1 and 1 or 0)\n"),
    'old contact': ("if hit and withdrawal then hit=beyondOld(from,to,boat,key,withdrawal,hit) end", ""),
    'attachment': ("        hit=hullHit(from,to,boat,hit)\n        if hit and withdrawal", "        if hit and withdrawal"),
    'resume': ("        sub,first=at,index+1\n", "        sub,first=at,index+2\n"),
    'next step': ("        sub,first=at,index+1\n", "        if at==steps then return true,'CLEAR' end\n        sub,first=at+1,start\n"),
    'previous': ("local previous=at==1 and a or physics.interpolate(a,b,(at-1)/steps)", "local previous=a"),
    'pose': ("local p=at==steps and b or physics.interpolate(a,b,at/steps)", "local p=b"),
    'quiet cargo': ("        if quiet and not withdrawal and not cargoRay.attached(hit.hitObject) then return false end\n",
                    "        if quiet and not withdrawal then return false end\n"),
    'quiet contact': ("        if quiet and not withdrawal and not cargo", "        if quiet and not cargo"),
    'entry face': ("hit=enteringFace(hit,previous,p,boat,withdrawal)\n", ""),
    'escape': ("        if hit then visit(a,b,key,hit) end\n", "        if hit and index%2==0 then visit(a,b,key,hit) end\n"),
    'clear line': ("            if hullHit(from,to,boat,hit) then return false end\n            first=index+1", "            first=index+1"),
    'depth': ("return 'D'..index,point(xy[1],xy[2],4-(cfg.waterOffset or 0))", "return 'D'..index,point(xy[1],xy[2],4)"),
}


def program(mode, seed, rays, mutant=None):
    from wake.test import lua, models
    boats = {p.relative_to(BASE / BOAT).as_posix(): p.read_bytes() for p in (BASE / BOAT / 'boats').glob('*.json')}
    text = (LAB / 'wake/mock.lua').read_text().split('local cases,total,saved,tables=')[0]
    text = once(text, 'setfenv(1,{', 'setfenv(1,{pcall=pcall,print=function() end,')
    text = once(text, '-- MODELS', lua(models(boats)))
    assert sha256((BASE / SCRIPTS / 'collision.lua').read_bytes()).hexdigest() == CONTROL
    for module in ('physics', 'units', 'shape-probes', 'cargo-ray'):
        assert not (FILES / (SCRIPTS + module + '.lua')).exists()
        text = once(text, '-- ' + module.upper(), shipped(SCRIPTS + module + '.lua'))
    world = (LAB / 'keel/world.lua').read_text().replace('-- FEATURE', 'true')
    plan = (LAB / 'helm535/mock.lua').read_text().split("if mode=='batch' or mode=='bad-plan' then")
    plan = "local mode='batch'\n" + plan[0].split('local reports=0')[0] + "if mode=='batch' then" + plan[1]
    plan = 'local cast=core.ps3HullRay\n' + plan
    mock = once((HERE / 'scope_mock.lua').read_text(), '-- SCOPE', mode)
    text = once(text, 'local control=(function()', world + plan + mock + (HERE / 'random_world.lua').read_text()
                + '\nlocal control=(function()')
    text = once(text, '-- CONTROL', shipped(SCRIPTS + 'collision.lua'))
    candidate = edited(SCRIPTS + 'collision.lua')
    if mode == 'full':   # every probe reports what stopped it, as in 5.35
        candidate = once(candidate, 'local function swept(sweep,a,b,boat,withdrawal,pathClear,quiet)\n',
                         'local function swept(sweep,a,b,boat,withdrawal,pathClear,quiet)\n    quiet=false\n')
    if mutant:
        candidate = once(candidate, *MUTANTS[mutant])
    text = once(text, '-- CANDIDATE', candidate)
    cases = once((HERE / 'cases.lua').read_text(), '-- SEED', str(seed))
    return text + once(cases, '-- RAYS', str(rays))


def run(job):
    from wake.test import lua51
    source = program(*job).encode()
    api = lua51()
    state = api.luaL_newstate()
    try:
        api.luaL_openlibs(state)
        err = api.luaL_loadbuffer(state, source, len(source), b'scope') or api.lua_pcall(state, 0, 1, 0)
        message = api.lua_tolstring(state, -1, None).decode()
        if len(job) == 4:
            return bool(err), 'mutant %-12s %s' % (job[3], ('noticed: ' if err else 'NOT NOTICED: ') + message)
        return (not err), 'seed %d %s' % (job[1], message)
    finally:
        api.lua_close(state)


if __name__ == '__main__':
    rays = int(sys.argv[1]) if len(sys.argv) > 1 else 400000
    seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    jobs = [(mode, seed * 7919, rays) for mode in ('full', 'cull', 'own') for seed in range(1, seeds + 1)] + [('off', 77, rays // 4)]
    broken = [(mode, 7919, max(rays, 1000000), name) for name in MUTANTS for mode in ('cull', 'full')]
    with ProcessPoolExecutor(8) as pool:
        results = list(pool.map(run, jobs))
        trials = list(pool.map(run, broken))
    # One of the two modes must notice: 'full' sees every ray and report, 'cull' the shortcuts of the game.
    for i in range(0, len(trials), 2):
        results.append(next((trial for trial in trials[i:i + 2] if trial[0]), trials[i]))
    for ok, message in results:
        print('' if ok else 'FAIL ', message[:260], sep='')
    sys.exit(not all(ok for ok, _ in results))

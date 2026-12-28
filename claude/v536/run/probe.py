"""Instrument a disposable copy of the Watercraft content: timers, a throttle hook and the step scripts.
Never used on the staged payload itself."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = 'scripts/Watercraft/'


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:120])
    return text.replace(old, new)


def player(text):
    mark = 'local function onUpdate(dt)\n'
    text = once(text, mark, """-- P536: temporary emulator copy only
local p536=require('scripts.Watercraft.p536')
p536.fields('pl.',collision,{'move','soundContact','afterSweep','configure'})
p536.fields('pl.row.',rowing,{'update','play','attach','start','stop','ready'})
p536.fields('pl.',crewPlayer,{'onUpdate','onFrame'})
p536.fields('pl.pad.',pad,{'camera','claim','row','reset'})
p536.fields('pl.stats.',rowerStats,{'power','spend'})
p536.fields('pl.crew.',crewRowing,{'thrustMultiplier','referencePower','capture'})
p536.fields('pl.',contactDiagnostics,{'observe'})
p536.fields('pl.',towUI,{'onFrame'})
acquire=p536.wrap('pl.acquire',acquire)
setCameraMode=p536.wrap('pl.setCameraMode',setCameraMode)
updateCamera=p536.wrap('pl.updateCamera',updateCamera)
neutralControls=p536.wrap('pl.neutralControls',neutralControls)
do
    local stock=slowFrames.motion
    slowFrames.motion=function(seconds,rays,reason,id) p536.motion(seconds,rays,reason);return stock(seconds,rays,reason,id) end
end
""" + mark)
    text = once(text, "input.getRangeActionValue('MoveForward')-input.getRangeActionValue('MoveBackward')",
                "(pad.p536 and pad.p536.throttle or input.getRangeActionValue('MoveForward')-input.getRangeActionValue('MoveBackward'))")
    text = once(text, "input.getRangeActionValue('MoveRight')-input.getRangeActionValue('MoveLeft')",
                "(pad.p536 and pad.p536.steer or input.getRangeActionValue('MoveRight')-input.getRangeActionValue('MoveLeft'))")
    text = once(text, 'local oarPauseSeen=false\n',
                "updateOarRipples=p536.wrap('pl.oarRipples',updateOarRipples)\nlocal oarPauseSeen=false\n")
    text = once(text, '        onUpdate=onUpdate,onFrame=onFrame,\n',
                "        onUpdate=p536.wrap('pl.TOTAL.onUpdate',onUpdate),onFrame=p536.wrap('pl.TOTAL.onFrame',onFrame),\n")
    return once(text, '        WC_BoatTarget=towUI.nativeTarget,\n', """        P536_Drive=function(data) pad.p536=data end,
        P536_View=function() cycleCamera() end,
        P536_Key=function(data) towUI.key({symbol=data.symbol,code=data.symbol=='escape' and input.KEY.Escape or -1}) end,
        P536_Clear=p536.clear,
        P536_Report=function(data) p536.report('player.'..data.label) end,
        WC_BoatTarget=towUI.nativeTarget,
""")


def world(text):
    mark = 'local function onUpdate(dt)\n'
    text = once(text, mark, """-- P536: temporary emulator copy only
local p536=require('scripts.Watercraft.p536')
p536.fields('gl.bridge.',bridge,{'submit','rider','stop'})
p536.fields('gl.',wake,{'update'})
p536.fields('gl.oars.',oarRipples,{'update','receive'})
p536.fields('gl.sound.',boatSound,{'update','contact'})
p536.fields('gl.crew.',crew,{'update','embark','release','target'})
p536.fields('gl.cargo.',cargo,{'sync'})
p536.fields('gl.lights.',lights,{'sync'})
p536.fields('gl.follow.',followerCarry,{'flush'})
p536.fields('gl.crewRowing.',crewRowing,{'publish','setRowers'})
prepareHeel=p536.wrap('gl.prepareHeel',prepareHeel)
syncCargo=p536.wrap('gl.syncCargo',syncCargo)
carryPassengers=p536.wrap('gl.carryPassengers',carryPassengers)
applyPose=p536.wrap('gl.applyPose',applyPose)
begin=p536.wrap('gl.begin',begin)
""" + mark)
    text = once(text, 'engineHandlers={onUpdate=function(dt)scanFollowers(dt);onUpdate(dt);followerCarry.flush()end,',
                "engineHandlers={onUpdate=p536.wrap('gl.TOTAL.onUpdate',function(dt)scanFollowers(dt);onUpdate(dt);followerCarry.flush()end),")
    return once(text, '        WCF_Status=crew.followStatus,\n', """        P536_ClearGlobal=p536.clear,
        P536_ReportGlobal=function(data) p536.report('global.'..data.label) end,
        P536_Place=function(data)
            local p=physics.copy(lastPose);p.x,p.y,p.yaw,p.speed,p.omega,p.vx,p.vy=data.x,data.y,data.yaw,0,0,0,0
            if riding then begin(p) end
        end,
        WCF_Status=crew.followStatus,
""")


def lua(value):
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        assert '\\' not in value and '\n' not in value
        return "'" + value.replace("'", "\\'") + "'"
    if isinstance(value, dict):
        return '{' + ','.join(f"['{k}']={lua(v)}" for k, v in value.items()) + '}'
    return '{' + ',\n    '.join(lua(v) for v in value) + '}'


def instrument(content, plan):
    """content: .../watercraft/content of a temporary copy. plan: dict(steps=[...], boat=record id)."""
    content = Path(content)

    def change(name, edit):
        path = content / (S + name)
        text = path.read_bytes().decode()
        windows = '\r\n' in text
        text = edit(text.replace('\r\n', '\n'))
        path.write_bytes((text.replace('\n', '\r\n') if windows else text).encode())

    change('player.lua', player)
    change('global.lua', world)
    for name in ('p536.lua', 'P536Global.lua', 'P536Menu.lua', 'P536Player.lua'):
        with (content / (S + name)).open('xb') as out:
            out.write((HERE / 'probe' / name).read_bytes())
    with (content / (S + 'p536plan.lua')).open('xb') as out:
        out.write(('return ' + lua(plan) + '\n').encode())
    with (content / 'Watercraft.omwscripts').open('ab') as out:
        out.write(f'\nGLOBAL: {S}P536Global.lua\nPLAYER: {S}P536Player.lua\nMENU: {S}P536Menu.lua\n'.encode())


def inventory(content, plan):
    """content: .../inventory-redone/content of a temporary copy: the window opened, scrolled and closed by steps."""
    _pack(Path(content), plan, 'inventoryextenderredone')


def stock(content, plan):
    """The same steps inside the boat mod's copy, for runs without the inventory mod (only steps that need no mod)."""
    _pack(Path(content), plan, 'Watercraft')


def _pack(content, plan, mod):
    folder = f'scripts/{mod}/'
    for name in ('P536PackGlobal.lua', 'P536Pack.lua'):
        text = (HERE / 'probe' / name).read_text()
        with (content / (folder + name)).open('x', newline='\n') as out:
            out.write(text.replace("'scripts.inventoryextenderredone.p536packplan'", f"'scripts.{mod}.p536packplan'"))
    with (content / (folder + 'p536packplan.lua')).open('xb') as out:
        out.write(('return ' + lua(plan) + '\n').encode())
    with (content / f'{mod}.omwscripts').open('ab') as out:
        out.write(f'\nGLOBAL: {folder}P536PackGlobal.lua\nPLAYER: {folder}P536Pack.lua\n'.encode())

"""5.41: MorrowRead. Opens the way the player faces, stand and turn with R3 (scripts), no page-edge sliver beside the spine (meshes).

  python -B claude/v541/reader/build_reader.py        writes claude/v541/reader/stage, checks that the bases are what 5.40 ships

The dotted light line down the spine, seen by one eye in 3D: the paper blocks' inner side walls (fore_edge, cream) stood 0.035 above the
brown spine strip. The eye that looks past the gutter saw that wall less than a pixel wide, so only on some rows. Now the strip lies just
under the leaves' inner edges and runs on below both, and the inner walls end below the strip: no wall is left to be seen, and no gap.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[2]
BASE = 'USRDIR/userdata/openmw/morrowread/content/'
STAGE = HERE / 'stage' / BASE
OLD = WORK / 'claude/v469/reader-stage' / BASE
MESHES = WORK / 'claude/reader451/stage' / BASE / 'Meshes/morrowread'
SHIPPED = json.loads((WORK / 'openmw-ps3/artifacts/diagnostics/v540-package-script540q/result.json').read_text())['unpacked']['files']


def once(text, old, new):
    assert text.count(old) == 1, (text.count(old), old[:100])
    return text.replace(old, new)


def generator(edited):
    source = (WORK / 'claude/reader451/folio.py').read_text(encoding='utf-8')
    source = once(source, 'HERE = Path(__file__).resolve().parent', f'HERE = Path({str(WORK / "claude/reader451")!r})')
    source = once(source, 'def band(shape, lo, hi, bottom, top, get_z, thickness):', 'def band(shape, lo, hi, bottom, top, get_z, thickness, parts=8, inner=None):')
    if edited:
        # The page-block walls share the leaves' twelve columns: with eight, the chords differed and the cover showed between them.
        source = once(source, '    for i in range(8):\n        a, b = lo+(hi-lo)*i/8, lo+(hi-lo)*(i+1)/8\n',
                      '    for i in range(parts):\n        a, b = lo+(i/parts)*(hi-lo), lo+((i+1)/parts)*(hi-lo)\n')
        source = once(source, "uv = ((i/8,1),((i+1)/8,1),((i+1)/8,0),(i/8,0))", "uv = ((i/parts,1),((i+1)/parts,1),((i+1)/parts,0),(i/parts,0))")
        source = once(source, "    shape.quad(((lo,top,za-thickness),(lo,bottom,za-thickness),(lo,bottom,za),(lo,top,za)))\n"
                      "    shape.quad(((hi,bottom,zb-thickness),(hi,top,zb-thickness),(hi,top,zb),(hi,bottom,zb)))\n",
                      "    ta, tb = (inner if inner is not None and abs(x) < .1 else z for x, z in ((lo, za), (hi, zb)))\n"
                      "    shape.quad(((lo,top,za-thickness),(lo,bottom,za-thickness),(lo,bottom,ta),(lo,top,ta)))\n"
                      "    shape.quad(((hi,bottom,zb-thickness),(hi,top,zb-thickness),(hi,top,tb),(hi,bottom,tb)))\n")
        source = once(source, 'band(edges, a,b,-5.09,5.09,leaf_height,.48)', 'band(edges, a,b,-5.09,5.09,leaf_height,.48,12,.06)')
        source = once(source, 'spine.quad(((-.24,-5.34,.107),(.24,-5.34,.107),(.24,5.34,.107),(-.24,5.34,.107)))',
                      'spine.quad(((-.24,-5.34,.138),(.24,-5.34,.138),(.24,5.34,.138),(-.24,5.34,.138)))')
        source = once(source, '(.13,-5.08,.11),(-.15,-5.08,.11)', '(.13,-5.08,.10),(-.15,-5.08,.10)')    # the ribbon goes in under the strip
    names = {'__name__': 'folio541', '__file__': str(WORK / 'claude/reader451/folio.py')}
    sys.path.insert(0, str(WORK / 'claude/reader451'))
    exec(compile(source, 'folio541', 'exec'), names)
    return names


def meshes(edited=True):
    space = generator(edited)
    return {name + '.nif': space['folio'](grip, turn, close, single) for name, grip, turn, close, single in space['variants']()}


def player(text):
    text = once(text, "local function cameraFrame(s,dt)\n    local free=s.o.camera==2\n    local reading=free and s.mode=='read'\n"
                "    local accept=reading and s.old.looking or false\n", """-- PS3 (5.41): R3 while standing: the right stick turns the reader with the book, R3 again locks the direction. A seat has its own (L3).
local TURN_SPEED,TURN_DEADZONE=2.0,0.2    -- as Sitting on Chairs: full stick about 115 degrees a second
local function seated()
    local seat=I.SittingOnChairs
    return (seat and seat.isSeated and seat.isSeated()) or false
end
local function toggleTurning()
    local s=state
    if not s or s.settle>0 or s.turn or seated() or I.UI.getMode() or core.isWorldPaused() then return end
    s.turning=not s.turning
    return true    -- the page says so (view.lua): the engine hides message boxes with the HUD, which the reader switches off
end
local function turnRate()
    local x=input.getAxisValue(input.CONTROLLER_AXIS.RightX)
    local a=math.abs(x)
    if a<=TURN_DEADZONE then return 0 end
    local v=math.min(1,(a-TURN_DEADZONE)/(1-TURN_DEADZONE))
    return (x>0 and 1 or -1)*v*v*TURN_SPEED
end
local function cameraFrame(s,dt)
    local free=s.o.camera==2
    local reading=free and s.mode=='read'
    -- While turning, the stick does not also look around the book (Camera: Free).
    local accept=reading and s.old.looking and not s.turning or false
""")
    # The engine's "looking" switch turns the player to heading 0 (north) and level when it goes off (controlswitch.cpp: rotateObject(player, Vec3f())).
    # So every opening, and with Camera: Free every menu, faced north. The reader clears the turn request each frame anyway: leave the switch alone.
    text = once(text, "    if accept~=s.lookActive then\n        Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,accept)\n        s.lookActive=accept\n    end\n",
                "    -- PS3 (5.41): the engine's Looking switch is left alone: switching it off turns the player to north.\n    s.lookActive=accept\n")
    text = once(text, "    Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,false)\n", "")
    text = once(text, "    if old.looking~=nil then Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,old.looking) end\n",
                "    -- Only for saves made with the book open before 5.41, which had it off.\n    if old.looking then Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,true) end\n")
    text = once(text, "    if seat and seat.turnRate then self.controls.yawChange=seat.turnRate()*dt end\n",
                "    if seat and seat.turnRate then self.controls.yawChange=seat.turnRate()*dt end\n"
                "    if s.turning then self.controls.yawChange=turnRate()*dt end\n")
    text = once(text, "    cameraFrame(s,dt)\n    if s.job then\n", "    if s.turning and seated() then s.turning=false; draw() end\n    cameraFrame(s,dt)\n    if s.job then\n")
    return once(text, "        onControllerButtonPress=function(id) return action(buttons[id]) end,\n", """        onControllerButtonPress=function(id)
            if id==b.RightStick then
                if not state then return end
                if toggleTurning() then draw() end
                return false
            end
            return action(buttons[id])
        end,
""")


def view(text):
    text = once(text, "        center(guide,'Cross / Move to select',390,19)\n        center(guide,'Circle to return',419,19)\n    end\n    surface.paint(",
                "        center(guide,'Cross / Move to select',390,19)\n        center(guide,'Circle to return',419,19)\n"
                "        -- PS3 (5.41)\n        if s.mode=='options' then center(guide,'Standing: R3 to turn, R3 to lock',448,16) end\n    end\n    surface.paint(")
    # The foot of the right-hand page: the page number's place while turning is on. The number is back once R3 has locked the direction.
    text = once(text, "local function centeredLines(", "-- PS3 (5.41)\nlocal TURNING='Right stick turns you – R3 locks'\nlocal function centeredLines(")
    text = once(text, "local function page(s,num)\n", "local function page(s,num,foot)\n")
    text = once(text, "    center(out,tostring(num),480,18)\n", "    if foot then center(out,foot,480,18,true) else center(out,tostring(num),480,18) end\n")
    text = once(text, "        left,right=page(s,s.page),page(s,s.page+1)\n    else\n        left=''\n        right=page(s,s.page)\n    end\n",
                "        left,right=page(s,s.page),page(s,s.page+1,s.turning and TURNING)\n    else\n        left=''\n        right=page(s,s.page,s.turning and TURNING)\n    end\n"
                "    if s.turning and right=='' then right={}; center(right,TURNING,480,18,true); right=table.concat(right) end\n")
    assert text.count("    surface.paint(table.concat(guide),table.concat(out),s.o.light)\n") == 2
    text = text.replace("    surface.paint(table.concat(guide),table.concat(out),s.o.light)\n",
                        "    if s.turning then center(out,TURNING,484,16,true) end\n    surface.paint(table.concat(guide),table.concat(out),s.o.light)\n")
    return text


def readme(text):
    return once(text, "direction. This works while reading too.\n", "direction. This works while reading too.\n\n"
                "Standing up, press R3 (DualShock 3) while the book is open: the right\nstick turns you around with the book, and R3 again locks the direction.\n")


def main():
    digest = lambda data: sha256(data).hexdigest()
    before, after = meshes(False), meshes(True)
    done = {}
    for name in before:
        key = BASE + 'Meshes/morrowread/' + name
        assert digest(before[name]) == SHIPPED[key] == digest((MESHES / name).read_bytes()), name      # the generator is the shipped one's
        assert after[name] != before[name], name
        done['Meshes/morrowread/' + name] = after[name]
    for name, edit in (('scripts/morrowread/player.lua', player), ('scripts/morrowread/view.lua', view), ('morrowread/books/Read me.txt', readme)):
        data = (OLD / name).read_bytes()
        assert digest(data) == SHIPPED[BASE + name], name
        text, crlf = data.decode('utf-8'), b'\r\n' in data
        text = edit(text.replace('\r\n', '\n'))
        done[name] = (text.replace('\n', '\r\n') if crlf else text).encode('utf-8')
    for name, data in done.items():
        (STAGE / name).parent.mkdir(parents=True, exist_ok=True)
        (STAGE / name).write_bytes(data)
    found = {p.relative_to(STAGE).as_posix() for p in STAGE.rglob('*') if p.is_file()}
    assert found == set(done), found ^ set(done)
    print(len(done), 'files staged:', len(before), 'meshes and', len(done) - len(before), 'texts')


if __name__ == '__main__':
    assert __debug__
    main()

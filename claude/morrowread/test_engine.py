"""Run the packaged reader inside a private desktop OpenMW 0.51 configuration.

Usage: python test_engine.py /path/to/openmw "/path/to/Morrowind/Data Files"
The test driver is appended to a temporary copy of the player script. Production
handlers, VFS file reads, UI creation, actor equipment and storage use OpenMW.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from build_assets import DATA

DRIVER = """
local function expect(condition,message)
    assert(condition, 'MorrowRead test: '..message)
end
local function run()
    local h=production.engineHandlers
    local function untilTrue(f,why)
        for _=1,1800 do
            if f() then return end
            coroutine.yield()
        end
        error('Timeout waiting for '..why..' (mode '..tostring(state and state.mode)..')')
    end
    local function press(button)
        h.onControllerButtonPress(button)
        coroutine.yield()
    end
    local inv=Actor.inventory(self)
    untilTrue(function() return inv:find('morrowread') end,'inventory book')
    local old=Actor.getEquipment(self,right)
    core.sendGlobalEvent('UseItem',{object=inv:find('morrowread'),actor=self})
    untilTrue(function() return state and state.mode=='library' and state.settle==0 end,'library')
    expect(#state.files==1,'sample file missing')
    expect(I.MorrowRead.isOpen(),'chair gate')
    local clock=core.getSimulationTime()
    print('MorrowRead TEST library, simulation clock '..clock)
    press(b.A)
    untilTrue(function() return state.mode=='read' end,'text: '..tostring(state.error))
    expect(state.book.title=='The Window Seat','EPUB metadata')
    expect(state.pages[1].text:find('By the window',1,true),'first chapter text')
    expect(Actor.getEquipment(self,right).recordId=='morrowread_hold_one','one-handed mesh')
    -- Force large type and compact view through the actual settings controls.
    press(b.A)
    for _=1,5 do press(b.DPadDown) end
    press(b.A)
    untilTrue(function() return state.mode=='options' end,'view reflow')
    press(b.DPadDown)
    press(b.A)
    untilTrue(function() return Actor.getEquipment(self,right).recordId=='morrowread_hold_two' end,'two-handed mesh')
    press(b.DPadDown)
    for _=1,3 do
        press(b.A)
        untilTrue(function() return state.mode=='options' end,'font reflow')
    end
    press(b.DPadDown)
    press(b.A)
    expect(state.o.light==5,'brightness')
    press(b.B)
    expect(#state.pages>1,'sample must paginate')
    press(b.DPadRight)
    untilTrue(function() return not state.turn end,'page turn')
    expect(state.page==2,'next page')
    press(b.A)
    press(b.DPadDown); press(b.DPadDown); press(b.A)
    local anchor=section:get('bookmark/'..state.path)
    expect(anchor and anchor.offset>1,'bookmark serialization')
    press(b.DPadDown); press(b.DPadDown); press(b.A)
    untilTrue(function() return state.mode=='options' end,'spread reflow')
    expect(state.o.spread==2,'double-page mode')
    press(b.B)
    while state.chapter==1 do
        press(b.DPadRight)
        untilTrue(function() return not state.turn and state.mode=='read' end,'chapter turn')
    end
    expect(state.chapter==2,'spine order')
    press(b.A)
    for _=1,3 do press(b.DPadDown) end
    press(b.A)
    untilTrue(function() return state.mode=='read' end,'bookmark jump')
    expect(state.chapter==1 and state.pages[state.page].offset<=anchor.offset,'reflowed bookmark')
    expect(core.getSimulationTime()>clock,'world did not advance')
    print('MorrowRead TEST page turns, reflow, grips, views, brightness, bookmark, world clock '..core.getSimulationTime())
    local resume=state.page
    press(b.B)
    untilTrue(function() return not I.MorrowRead.isOpen() and not inv:find('morrowread_hold_two') end,'close')
    expect(Actor.getEquipment(self,right)==old,'original equipment')
    core.sendGlobalEvent('UseItem',{object=inv:find('morrowread'),actor=self})
    untilTrue(function() return state and state.mode=='library' and state.settle==0 end,'second library open')
    press(b.A)
    untilTrue(function() return state.mode=='read' end,'resume')
    expect(state.chapter==1 and state.page==resume,'saved place')
    press(b.B)
    print('MorrowRead TEST PASS')
end
local test=coroutine.create(run)
local frame=production.engineHandlers.onFrame
production.engineHandlers.onFrame=function(dt)
    frame(dt)
    local ok,err=coroutine.resume(test)
    if not ok then print('MorrowRead TEST FAIL '..tostring(err)); core.quit()
    elseif coroutine.status(test)=='dead' then core.quit() end
end
return production
"""


def main():
    exe, morrowind = [Path(a).resolve() for a in sys.argv[1:]]
    work = Path(tempfile.mkdtemp(prefix="MorrowRead-0.51-"))
    override = work / "override"
    script = Path("scripts/morrowread/player.lua")
    (override / script).parent.mkdir(parents=True)
    original = (DATA / script).read_text(encoding="utf-8")
    start = "return {\n    interfaceName='MorrowRead'"
    assert original.count(start) == 1
    (override / script).write_text(original.replace(start, start.replace("return {", "local production={")) + DRIVER, encoding="utf-8")
    (work / "user").mkdir()
    (work / "openmw.cfg").write_text(f'''data="{morrowind}"
data="{DATA}"
data-local="{override}"
user-data="{work / 'user'}"
content=Morrowind.esm
content=MorrowRead.esp
content=morrowread.omwscripts
fallback-archive=Morrowind.bsa
skip-menu=1
start=Seyda Neen, Census and Excise Office
no-grab=1
''', encoding="utf-8")
    (work / "settings.cfg").write_text("[Video]\nwindow mode = 2\nresolution x = 800\nresolution y = 600\nframerate limit = 30\n", encoding="utf-8")
    environment = {**os.environ, "OPENMW_DECOMPRESS_TEXTURES": "1", "OPENMW_LOG_LEVEL": "INFO"}
    # Keep the test independent of the player's launcher and settings.
    si = subprocess.STARTUPINFO() if os.name == "nt" else None
    if si:
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
    print(work, flush=True)
    with (work / "process.log").open("wb") as log:
        result = subprocess.run([exe, "--replace=config", "--config", work, "--no-grab"], cwd=exe.parent,
                                env=environment, stdout=log, stderr=subprocess.STDOUT, timeout=180,
                                startupinfo=si)
    output = "\n".join(f.read_text(errors="replace") for f in work.rglob("*.log"))
    print("\n".join(line for line in output.splitlines() if "MorrowRead TEST" in line or "Lua error" in line))
    assert result.returncode == 0 and 'MorrowRead TEST PASS' in output, f"See logs in {work}"


if __name__ == "__main__":
    main()

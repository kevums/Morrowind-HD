"""Exercise the production Lua reader and its glyph packets in desktop OpenMW's Lua VM.

Unmodified desktop OpenMW has no console print binding. A private adapter records
its arguments here; the signed PS3 fixture verifies the actual texture upload.
"""
from pathlib import Path
import os,sys,tempfile,subprocess,json,shutil,threading,time,ctypes
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'morrowread'))
import test_engine as previous
DATA=HERE/'stage/USRDIR/userdata/openmw/morrowread/content'
DIAG=HERE.parents[1]/'openmw-ps3/artifacts/diagnostics/v451-reader-layout'
ADAPTER='''local api={}
function api.open(strike) assert(strike:sub(1,4)=='MRI1'); print('MR_STAMP strike '..#strike) end
local function summary(run)
    assert(#run%8==0)
    local hash=0
    for i=1,#run do hash=(hash*131+run:byte(i))%2147483629 end
    return #run/8 ..'@'..hash
end
function api.paint(left,right,light) print('MR_STAMP paint '..summary(left)..' '..summary(right)..' '..light) end
function api.turn(face,light) print('MR_STAMP turn '..summary(face)..' '..light) end
function api.close() print('MR_STAMP close') end
function api.syncAttachment() end
return api
'''
script=previous.DRIVER.replace("state.pages[1].text:find('By the window',1,true)", "state.heading=='By the window' and state.pages[1].text:find('A traveler',1,true)")
script=script.replace("    -- Force large type", "    expect(state.o.spread==2,'default facing pages')\n    state.o.spread=1; layout(1,function() end); draw()\n    -- Force large type")
script=script.replace("recordId=='morrowread_hold_two' end,'two-handed mesh'", "recordId=='morrowread_s_two' end,'two-handed single-page mesh'")
script=script.replace("    press(b.B)\n    expect(#state.pages>1", "    state.mode='options'; draw(); press(b.B)\n    expect(#state.pages>1")
script=script.replace("    expect(state.chapter==2,'spine order')", "    expect(state.chapter==2,'spine order')\n    untilTrue(function() return not state.turn end,'chapter turn completion')")
script=script.replace("    expect(Actor.getEquipment(self,right)==old,'original equipment')", "    expect(Actor.getEquipment(self,right)==old,'original equipment')")
script=script.replace("    local old=Actor.getEquipment(self,right)", """    local priorCamera=camera.getMode()
    local priorFov=camera.getFieldOfView()
    local priorZoom=I.Camera.getBaseThirdPersonDistance()
    local old=Actor.getEquipment(self,right)""")
script=script.replace("    expect(Actor.getEquipment(self,right)==old,'original equipment')", """    expect(Actor.getEquipment(self,right)==old,'original equipment')
    expect(camera.getMode()==priorCamera,'original camera mode')
    expect(math.abs(camera.getFieldOfView()-priorFov)<0.0001,'original camera FOV')
    expect(I.Camera.getBaseThirdPersonDistance()==priorZoom,'original third-person zoom')
    print('MorrowRead TEST original gear, camera mode, FOV and zoom restored')""")
script=script.replace("    local resume=state.page", """    local held=Actor.getEquipment(self,right)
    state.o.view=3; setView()
    untilTrue(function() return Actor.getEquipment(self,right) and Actor.getEquipment(self,right).recordId=='morrowread_close_two' end,'Close grip')
    state.o.view=2; setView()
    untilTrue(function() return camera.getMode()==camera.MODE.ThirdPerson and Actor.getEquipment(self,right).recordId=='morrowread_hold_two' end,'over shoulder')
    state.o.view=1; setView()
    untilTrue(function() return camera.getMode()==camera.MODE.FirstPerson and Actor.getEquipment(self,right).recordId=='morrowread_hold_two' end,'in hand')
    local resume=state.page""")
NOVEL="""
local survey=coroutine.create(function()
    local tick=coroutine.yield
    local file=assert(vfs.open('morrowread/books/novel.epub'))
    local book=epub.open(file,tick)
    local count,bytes=0,0
    local g=typeset.geometry({font=2})
    for i=1,#book.chapters do
        local body,heading=epub.chapter(book,i,tick)
        local pages=typeset.paginate(body,g,heading,tick)
        local reconstructed={}
        for _,p in ipairs(pages) do
            if p.heading then reconstructed[#reconstructed+1]=table.concat(p.heading,' ') end
            reconstructed[#reconstructed+1]=p.text
            for line in (p.text..'\\n'):gmatch('(.-)\\n') do
                assert(typeset.width(line,g.fs)<=296.01, 'body overflow '..line)
            end
        end
        assert(table.concat(reconstructed):gsub('%s+','')==body:gsub('%s+',''),'missing or repeated chapter text')
        count=count+#pages; bytes=bytes+#body
        if i%8==0 then print('MorrowRead TEST novel sections '..i..' pages '..count) end
    end
    assert(bytes==697990 and #book.chapters==65 and count>500)
    file:close()
    print('MorrowRead TEST PASS novel '..count..' pages, '..bytes..' bytes, 65 sections')
end)
local frame=production.engineHandlers.onFrame
production.engineHandlers.onFrame=function(dt)
    frame(dt)
    for _=1,12 do
        local ok,err=coroutine.resume(survey)
        if not ok then print('MorrowRead TEST FAIL '..tostring(err)); core.quit(); return end
        if coroutine.status(survey)=='dead' then core.quit(); return end
    end
end
return production
"""
SEATED=script.replace('    local priorCamera=camera.getMode()', """    core.sendGlobalEvent('ReaderSeatFixture',self)
    untilTrue(function() return self.cell and self.cell.name=="Seyda Neen, Arrille's Tradehouse" end,'chair cell')
    for _=1,40 do camera.setYaw(math.pi); coroutine.yield() end
    print('MR_SEAT sit')
    untilTrue(function() return I.SittingOnChairs.isSeated() end,'native activation of seat')
    print('MorrowRead TEST sitting in Tradehouse')
    local priorCamera=camera.getMode()""").replace('    local clock=core.getSimulationTime()',"""    print('MR_SEAT reading')
    for _=1,22 do coroutine.yield() end
    expect(I.SittingOnChairs.isSeated(),'reader input stood player up')
    local clock=core.getSimulationTime()""").replace("    print('MorrowRead TEST PASS')","""    expect(I.SittingOnChairs.isSeated(),'seated after closing')
    for _=1,16 do coroutine.yield() end
    print('MR_SEAT stand')
    untilTrue(function() return not I.SittingOnChairs.isSeated() end,'standing')
    print('MorrowRead TEST PASS')""")
def seat_keys(process,work):
    from test_folio import window_handle
    keys=set()
    while process.poll() is None:
        time.sleep(0.08)
        log=work/'openmw.log'
        if not log.exists(): continue
        data=log.read_text(errors='replace')
        for key in ('sit','reading','stand'):
            if key not in keys and ('MR_SEAT '+key) in data:
                window=window_handle(process.pid)
                if window:
                    keys.add(key)
                    ctypes.windll.user32.PostMessageW(window,0x100,0x20,1 | (0x39<<16))
                    time.sleep(.15)
                    ctypes.windll.user32.PostMessageW(window,0x101,0x20,1 | (0x39<<16) | (3<<30))
def main():
    exe=Path(os.environ['TEMP'])/'MorrowRead-engine-test/runtime/openmw.exe'
    owned=HERE.parents[1]/'Morrowind/Data Files'
    work=Path(tempfile.mkdtemp(prefix='MorrowRead-451-layout-'))
    override=work/'override'; sd=override/'scripts/morrowread';sd.mkdir(parents=True)
    lua=(DATA/'scripts/morrowread/player.lua').read_text(encoding='utf-8')
    anchor="return {\n    interfaceName='MorrowRead'"
    assert lua.count(anchor)==1
    novel='--novel' in sys.argv
    seated='--seated' in sys.argv
    if novel:
        lib=override/'morrowread/books';lib.mkdir(parents=True)
        shutil.copyfile(exe.parents[1]/'novel.epub',lib/'novel.epub')
    (sd/'player.lua').write_text(lua.replace(anchor,anchor.replace('return {','local production={'))+(NOVEL if novel else SEATED if seated else script),encoding='utf-8')
    (sd/'view.lua').write_text((DATA/'scripts/morrowread/view.lua').read_text(encoding='utf-8').replace("require('openmw.morrowread')","require('scripts.morrowread.trace')"),encoding='utf-8')
    (sd/'trace.lua').write_text(ADAPTER,encoding='utf-8')
    (work/'user').mkdir()
    (work/'openmw.cfg').write_text(f'data="{owned}"\ndata="{DATA}"\ndata-local="{override}"\nuser-data="{work / "user"}"\ncontent=Morrowind.esm\ncontent=MorrowRead.esp\ncontent=morrowread.omwscripts\nfallback-archive=Morrowind.bsa\nskip-menu=1\nstart=Seyda Neen, Census and Excise Office\nno-grab=1\n',encoding='utf-8')
    if seated:
        cfg=work/'openmw.cfg'
        contents=cfg.read_text().replace('content=MorrowRead.esp','content=Tribunal.esm\ncontent=Bloodmoon.esm\ncontent=MorrowRead.esp')
        chairs=(HERE.parent/'v450/stage/USRDIR/userdata/openmw/sitting-on-chairs/content')
        cfg.write_text(contents+f'data="{chairs}"\ncontent=sittingonchairs.ESP\ncontent=sit_on_furniture.omwscripts\ncontent=testseat.omwscripts\n')
        (override/'testseat.omwscripts').write_text('GLOBAL: scripts/testseat.lua\n')
        (override/'scripts/testseat.lua').write_text("""local util=require('openmw.util')
return {eventHandlers={ReaderSeatFixture=function(player)
player:teleport("Seyda Neen, Arrille's Tradehouse",util.vector3(-222,-150,420),{rotation=util.transform.rotateZ(math.pi)})
end}}""")
    (work/'settings.cfg').write_text('[Video]\nwindow mode = 2\nresolution x = 800\nresolution y = 600\nframerate limit = 30\n'); print(work,flush=True)
    env={**os.environ,'OPENMW_DECOMPRESS_TEXTURES':'1','OPENMW_LOG_LEVEL':'INFO'}
    si=subprocess.STARTUPINFO();si.dwFlags|=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
    with (work/'process.log').open('wb') as log:
        with subprocess.Popen([exe,'--replace=config','--config',work,'--no-grab'],cwd=exe.parent,env=env,stdout=log,stderr=subprocess.STDOUT,startupinfo=si) as result:
            if seated: threading.Thread(target=seat_keys,args=(result,work),daemon=True).start()
            try: result.wait(timeout=180)
            finally:
                if result.poll() is None: result.terminate()
    output=(work/'openmw.log').read_text(errors='replace')
    lines=[s for s in output.splitlines() if 'MorrowRead TEST' in s or 'MR_STAMP' in s or 'Lua error' in s]
    print('\n'.join(lines[-15:])); assert result.returncode==0 and 'MorrowRead TEST PASS' in output,work
    DIAG.mkdir(exist_ok=True); (DIAG/('novel.log' if novel else 'seated.log' if seated else 'desktop-lua.log')).write_text('\n'.join(lines)+'\n')
    if not novel and not seated:
        (DIAG/'result.json').write_text(json.dumps(dict(engine='Desktop OpenMW 0.51.0',adapter='Native paint call capture',turns=sum('MR_STAMP turn' in s for s in lines),paints=sum('MR_STAMP paint' in s for s in lines),passed=True),indent=2)+'\n')
if __name__=='__main__':main()

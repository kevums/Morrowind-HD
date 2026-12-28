"""Drive the released reader handlers in an isolated desktop renderer and capture its folio."""
import ctypes
from itertools import groupby
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

from PIL import Image, ImageDraw
from test_folio import proof_texture, window_handle
from test_layout_in_game import DATA, HERE, ADAPTER

OUT=HERE.parents[1]/'openmw-ps3/artifacts/diagnostics/v451-reader-camera'
DRIVER="""
local function test()
    local function wait(predicate)
        for i=1,900 do if predicate() then return end; coroutine.yield() end
        error('timed out in '..tostring(state and state.mode))
    end
    local function press(id) production.engineHandlers.onControllerButtonPress(id);coroutine.yield() end
    local function capture(name)
        for i=1,40 do coroutine.yield() end
        local item=Actor.getEquipment(self,right)
        print('MR_VIEW '..name..' camera='..camera.getMode()..' stance='..Actor.getStance(self)
            ..' right='..tostring(item and item.recordId)..' anim='..anim.getActiveGroup(self,anim.BONE_GROUP.RightArm))
        assert(Actor.getStance(self)==Actor.STANCE.Weapon,'failed to draw '..name)
        print('MR_CAPTURE '..name)
        wait(function()
            local f=vfs.open('proof-step.txt')
            if not f then return false end
            local v=f:read('*a');f:close();return v==name
        end)
    end
    local function option(i)
        press(b.A);for n=2,i do press(b.DPadDown) end
        assert(state.mode=='options' and state.index==i)
    end
    local inv=Actor.inventory(self)
    wait(function() return inv:find('morrowread') end)
    core.sendGlobalEvent('ReaderCameraStand',self)
    wait(function() return self.cell.name=="Seyda Neen, Arrille's Tradehouse" end)
    for _=1,60 do coroutine.yield() end
    assert(prefs().camera==1)
    section:set('options',{view=1,hold=2})
    assert(prefs().camera==1 and prefs().hold==2)
    local initialLooking=Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking)
    local fp=camera.getFirstPersonOffset()
    local originalHud=I.UI.isHudVisible()
    local function open()
        core.sendGlobalEvent('UseItem',{object=inv:find('morrowread'),actor=self})
        wait(function() return state and state.mode=='library' and state.settle==0 end)
        press(b.A);wait(function() return state.mode=='read' end)
    end
    open()
    local clock=core.getSimulationTime()
    assert(not Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking))
    capture('locked')
    option(5);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
    assert(state.o.spread==1 and Actor.getEquipment(self,right).recordId=='morrowread_s_two')
    capture('single')
    local p=state.page
    press(b.DPadRight)
    wait(function() return state.turn and Actor.getEquipment(self,right).recordId=='morrowread_st_two_next' end)
    wait(function() return not state.turn end);assert(state.page==p+1)
    press(b.DPadLeft)
    wait(function() return state.turn and Actor.getEquipment(self,right).recordId=='morrowread_st_two_prev' end)
    wait(function() return not state.turn end);assert(state.page==p)
    option(5);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
    assert(state.o.spread==2 and Actor.getEquipment(self,right).recordId=='morrowread_hold_two')
    option(10);press(b.A);assert(state.o.camera==2)
    press(b.DPadDown);press(b.DPadRight);press(b.DPadRight)
    press(b.DPadDown);press(b.DPadRight)
    press(b.DPadDown);press(b.DPadRight)
    assert(state.o.pan==5 and state.o.tilt==4 and state.o.distance==4)
    press(b.B);capture('free-framed')
    local beforeLook=self.position
    print('MR_NATIVE_LOOK')
    wait(function() return math.abs(state.lookYaw)>.12 end)
    capture('free-look')
    local yaw=state.lookYaw
    for i=1,12 do coroutine.yield() end
    assert(math.abs(state.lookYaw-yaw)<.015,'idle camera drift')
    local moved=self.position-beforeLook
    assert(math.abs(moved.x)<1 and math.abs(moved.y)<1,'look moved the reader horizontally '..tostring(moved))
    local equipment=Actor.getEquipment(self,right)
    assert(equipment and equipment.recordId=='morrowread_hold_two')
    local readPage=state.page
    option(10);assert(state.page==readPage);press(b.A);press(b.B)
    assert(state.o.camera==1 and state.lookYaw==0)
    capture('relocked')
    assert((camera.getFirstPersonOffset()-fp):length()<0.001)
    for viewIndex=2,3 do
        option(6);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
        assert(state.o.view==viewIndex)
        capture('locked-view-'..viewIndex)
        option(5);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
        local suffix=viewIndex==3 and 'c_two' or 'two'
        assert(Actor.getEquipment(self,right).recordId=='morrowread_s_'..suffix)
        capture('single-view-'..viewIndex)
        option(7);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
        assert(Actor.getEquipment(self,right).recordId=='morrowread_s_'..(viewIndex==3 and 'c_one' or 'one'))
        capture('single-one-view-'..viewIndex)
        press(b.DPadRight)
        wait(function() return state.turn and Actor.getEquipment(self,right).recordId=='morrowread_st_'..(viewIndex==3 and 'c_one' or 'one')..'_next' end)
        wait(function() return not state.turn end)
        press(b.DPadLeft);wait(function() return not state.turn end)
        option(7);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
        option(5);press(b.A);wait(function() return state.mode=='options' end);press(b.B)
        option(10);press(b.A);press(b.B);capture('free-view-'..viewIndex)
        if viewIndex==2 then option(10);press(b.A);press(b.B) end
    end
    assert(core.getSimulationTime()>clock and self.controls.movement==0 and self.controls.sideMovement==0)
    production.engineHandlers.onControllerButtonPress(b.B)
    input.activateTrigger('Inventory') -- same Circle press also delivered to the native binding
    coroutine.yield()
    wait(function() return not I.MorrowRead.isOpen() end)
    assert(not I.UI.getMode() and not core.isWorldPaused(),'closing Circle opened the inventory')
    input.activateTrigger('Inventory')
    wait(function() return I.UI.getMode()==I.UI.MODE.Interface end)
    I.UI.setMode();wait(function() return not I.UI.getMode() end)
    assert(Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking)==initialLooking)
    assert(I.UI.isHudVisible()==originalHud)
    assert((camera.getFirstPersonOffset()-fp):length()<0.001)
    open();assert(state.o.camera==2 and state.o.distance==4 and state.o.pan==5)
    option(10);press(b.A);press(b.B);press(b.B)
    print('MR_CAMERA_PASS default, migration, real look axis, settled framing, both layouts, three views, held item, clock, storage, closing Circle versus the next Inventory press and restoration')
end
local testRun=coroutine.create(test)
local frame=production.engineHandlers.onFrame
production.engineHandlers.onFrame=function(dt)
    frame(dt)
    local ok,err=coroutine.resume(testRun)
    if not ok then print('MR_CAMERA_FAIL '..tostring(err));core.quit()
    elseif coroutine.status(testRun)=='dead' then core.quit() end
end
return production
"""

def key(hwnd,vk,scan,down):
    ctypes.windll.user32.PostMessageW(hwnd,0x100 if down else 0x101,vk,1|(scan<<16)|(0 if down else (3<<30)))

def proofs():
    for names,name,labels in (
        (('locked','single'),'single-vs-double',('Double','Single')),
        (('locked-view-2','single-view-2','locked-view-3','single-view-3'),'more-single-views',
        ('Shoulder, double','Shoulder, single','Close, double','Close, single')),
        (('locked','free-framed','free-look','relocked'),'camera-proof',('Locked','Free framing','Free look','Locked again'))
    ):
        plate=Image.new('RGB',(800,320*((len(names)+1)//2)))
        draw=ImageDraw.Draw(plate)
        for i,source in enumerate(names):
            with Image.open(OUT/(source+'.png')) as picture:
                picture.thumbnail((400,300));x,y=i%2*400,i//2*320
                plate.paste(picture,(x,y));draw.text((x+7,y+302),labels[i])
        plate.save(OUT/(name+'.jpg'),quality=95)
    # Compare the physical silhouette halfway down the same two screen frames.
    widths={}
    for name in ('locked','single'):
        with Image.open(OUT/(name+'.png')) as picture:
            xs=[x for x in range(picture.width) if picture.getpixel((x,330))[1]>125]
            widths[name]=[len(run) for _,points in groupby(enumerate(xs),lambda e:e[1]-e[0])
                          if len(run:=list(points))>45]
    assert len(widths['locked'])==2 and len(widths['single'])==1
    ratio=widths['single'][0]/max(widths['locked'])
    assert ratio>1.20, widths
    (OUT/'single-vs-double.json').write_text(json.dumps(dict(screen_y=330,paper_width_pixels=widths,
       width_ratio_to_larger_spread_page=round(ratio,3),engine='Desktop OpenMW 0.51.0',
       texture='labelled UV proof',view='Locked In hand, two-hand grip'),indent=2)+'\n')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='morrowread-camera-'))
    print(work,flush=True)
    patch=work/'override'
    scripts=patch/'scripts/morrowread'
    scripts.mkdir(parents=True)
    art=patch/'textures/morrowread'
    art.mkdir(parents=True)
    for face in ('left','right'):
        name='leaf_'+face+'.tga'
        proof_texture(DATA/'Textures/morrowread'/name,art/name,'The Window Seat',
                      ['A traveler took the chair nearest the window. The shutters stood open.'],1 if face=='left' else 2)
    anchor="return {\n    interfaceName='MorrowRead'"
    original=(DATA/'scripts/morrowread/player.lua').read_text(encoding='utf-8')
    assert original.count(anchor)==1
    (scripts/'player.lua').write_text(original.replace(anchor,anchor.replace('return {','local production={'))+DRIVER,encoding='utf-8')
    (scripts/'view.lua').write_text((DATA/'scripts/morrowread/view.lua').read_text(encoding='utf-8').replace("require('openmw.morrowread')","require('scripts.morrowread.trace')"),encoding='utf-8')
    (scripts/'trace.lua').write_text(ADAPTER,encoding='utf-8')
    (patch/'camera-test.omwscripts').write_text('GLOBAL: scripts/camera-stand.lua\n')
    (patch/'scripts/camera-stand.lua').write_text("""local util=require('openmw.util')
return {eventHandlers={ReaderCameraStand=function(player)
player:teleport("Seyda Neen, Arrille's Tradehouse",util.vector3(-222,-150,420),{rotation=util.transform.rotateZ(math.pi)})
end}}""")
    step=patch/'proof-step.txt';step.write_text('')
    (work/'openmw.cfg').write_text(f'data="{HERE.parents[1]/"Morrowind/Data Files"}"\ndata="{DATA}"\ndata-local="{patch}"\nuser-data="{work/"user"}"\ncontent=Morrowind.esm\ncontent=MorrowRead.esp\ncontent=morrowread.omwscripts\nfallback-archive=Morrowind.bsa\nskip-menu=1\nstart=Seyda Neen, Census and Excise Office\nno-grab=1\n')
    (work/'settings.cfg').write_text('[Video]\nwindow mode = 2\nresolution x = 800\nresolution y = 600\nframerate limit = 30\n')
    with (work/'openmw.cfg').open('a') as cfg: cfg.write('content=camera-test.omwscripts\n')
    exe=Path(os.environ['TEMP'])/'MorrowRead-engine-test/runtime/openmw.exe'
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    with (work/'process.log').open('wb') as log:
        proc=subprocess.Popen([exe,'--replace=config','--config',work,'--no-grab'],cwd=exe.parent,stdout=log,stderr=subprocess.STDOUT,
                      env={**os.environ,'OPENMW_LOG_LEVEL':'INFO','OPENMW_DECOMPRESS_TEXTURES':'1'},startupinfo=startup)
        done=set();sent=False
        try:
            deadline=time.monotonic()+150
            while proc.poll() is None and time.monotonic()<deadline:
                time.sleep(.10)
                logfile=work/'openmw.log'
                if not logfile.exists():continue
                text=logfile.read_text(errors='replace')
                if 'MR_CAMERA_FAIL' in text or 'Lua error' in text:break
                hwnd=window_handle(proc.pid)
                if not hwnd:continue
                if 'MR_NATIVE_LOOK' in text and not sent:
                    key(hwnd,0x66,0x4d,True);time.sleep(.21);key(hwnd,0x66,0x4d,False)
                    sent=True
                targets=[ln.split('MR_CAPTURE ')[1].strip() for ln in text.splitlines() if 'MR_CAPTURE ' in ln]
                for name in targets:
                    if name in done:continue
                    directory=work/'user/screenshots';before=set(directory.glob('*'))
                    key(hwnd,0x7b,0x58,True);time.sleep(.08);key(hwnd,0x7b,0x58,False)
                    for _ in range(60):
                        time.sleep(.06);images=set(directory.glob('*'))-before
                        if images:
                            image=next(iter(images))
                            try:
                                with Image.open(image) as img:img.verify()
                            except (OSError,SyntaxError):continue
                            shutil.copyfile(image,OUT/(name+'.png'));break
                    else:raise RuntimeError('missing capture '+name)
                    print(name,flush=True);done.add(name);step.write_text(name)
            text=(work/'openmw.log').read_text(errors='replace')
            (OUT/'desktop.log').write_text('\n'.join(l for l in text.splitlines() if 'MR_' in l or 'Lua error' in l)+'\n')
            assert 'MR_CAMERA_PASS' in text and len(done)==13,(work,done,text[-2300:])
            proofs()
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(10)
if __name__=='__main__':main()

"""Render actual held NIF geometry with a labelled UV proof in a private Windows OpenMW instance."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap
import time

from PIL import Image, ImageDraw, ImageFont
from folio import DATA, HERE

ROOT = HERE.parents[1]
OUT = ROOT / "openmw-ps3/artifacts/diagnostics/v451-folio-proof"


def proof_texture(source, dest, label, section, number):
    sheet = Image.open(source).convert("RGB")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype("C:/Windows/Fonts/cambria.ttc", 16)
    heading = ImageFont.truetype("C:/Windows/Fonts/cambriab.ttf", 20)
    accent, ink = (98,49,30), (59,42,28)
    draw.text((21,38), label, font=heading, fill=accent)
    draw.line((21,72,233,72), fill=accent, width=1)
    y=90
    for paragraph in section:
        for line in textwrap.wrap(paragraph, 27):
            draw.text((22,y),line,font=font,fill=ink)
            y += 24
        y += 10
    draw.text((125,463),str(number),font=font,fill=ink)
    sheet.save(dest)


def window_handle(pid):
    api=ctypes.windll.user32
    windows=[]
    @ctypes.WINFUNCTYPE(ctypes.c_bool,wintypes.HWND,wintypes.LPARAM)
    def visit(handle,_):
        owner=wintypes.DWORD()
        api.GetWindowThreadProcessId(handle,ctypes.byref(owner))
        title=ctypes.create_unicode_buffer(100)
        api.GetWindowTextW(handle,title,len(title))
        if owner.value==pid and "OpenMW" in title.value:
            windows.append(handle)
        return True
    api.EnumWindows(visit,0)
    return windows[0] if windows else 0


def main():
    exe=ROOT/".cache/wp110/runtime-win/OpenMW-0.51.0-Windows-x64/openmw.exe"
    OUT.mkdir(parents=True,exist_ok=True)
    labels=os.environ.get("MORROWREAD_MESH_POSES","hold_one hold_two turn_one_next close_one close_two shoulder").split()
    with tempfile.TemporaryDirectory(prefix="MorrowRead-451-mesh-") as temp:
        work=Path(temp)
        patch=work/"override"
        tex=patch/"Textures/morrowread"
        tex.mkdir(parents=True)
        texture=DATA/"Textures/morrowread"
        proof_texture(texture/"leaf_left.tga",tex/"leaf_left.tga","By the window",
                      ["A traveler took the chair nearest the window. The shutters stood open.",
                       "Across the street, a woman weighed six pears against a brass weight."],2)
        proof_texture(texture/"leaf_right.tga",tex/"leaf_right.tga","The traveler",
                      ["Each time she set a pear down the pan dipped a little and found its level again.",
                       "The traveler opened a folio on the table."],3)
        shutil.copyfile(tex/"leaf_right.tga",tex/"leaf_turn.tga")
        (patch/"scripts").mkdir()
        advance=patch/"folio-proof-index.txt"
        advance.write_text("1")
        (patch/"proof.omwscripts").write_text("GLOBAL: scripts/supply.lua\nPLAYER: scripts/hold.lua\n")
        ids=",".join("'morrowread_"+name+"'" for name in labels)
        (patch/"scripts/supply.lua").write_text("""
local world=require('openmw.world')
local types=require('openmw.types')
return {eventHandlers={ProofSupply=function(actor)
    for _,id in ipairs({"""+ids+""",'morrowread_strap'}) do
        if not id:find('shoulder') then world.createObject(id):moveInto(types.Actor.inventory(actor)) end
    end
end}}
""")
        (patch/"scripts/hold.lua").write_text("""
local camera=require('openmw.camera')
local core=require('openmw.core')
local self=require('openmw.self')
local I=require('openmw.interfaces')
local Actor=require('openmw.types').Actor
local anim=require('openmw.animation')
local vfs=require('openmw.vfs')
local util=require('openmw.util')
local labels={"""+ids+"""}
local slot=Actor.EQUIPMENT_SLOT
local current=0
local t=0
local last=''
local index=1
local poll=0
local shoulder
local shoulderSettings={morrowread_shoulder={14,27,-5,-.76,.55,50},
    morrowread_shoulder2={1,16,-2,-.52,.72,68},morrowread_shoulder3={2,21,-2,-.62,.66,63}}
return {engineHandlers={onInit=function() core.sendGlobalEvent('ProofSupply',self) end,
onFrame=function(dt)
    local inv=Actor.inventory(self)
    if not inv:find(labels[1]) then return end
    I.UI.setHudVisibility(false)
    if current==0 then camera.setMode(camera.MODE.FirstPerson) end
    t=t+dt
    if t<.5 then return end
    poll=poll+dt
    if poll>.18 then
        poll=0
        local f=vfs.open('folio-proof-index.txt')
        if f then index=tonumber(f:read('*a')) or index; f:close() end
    end
    local pose=anim.getActiveGroup(self,anim.BONE_GROUP.RightArm)
    if pose~=last then
        last=pose
        print('FOLIO_POSE '..pose..' '..t)
        if pose=='idle1h' then anim.setSpeed(self,pose,0) end
    end
    if shoulder then
        camera.setExtraYaw(shoulder[4])
        camera.setExtraPitch(shoulder[5])
        local off=util.vector2(shoulder[2],shoulder[3])
        if camera.getFocalPreferredOffset()~=off then
            camera.setFocalPreferredOffset(off)
            camera.instantTransition()
        end
    end
    if index>#labels then core.quit(); return end
    if current~=index then
        current=index
        local id=labels[index]
        local shown=id
        if shoulderSettings[id] then
            shoulder=shoulderSettings[id]
            if I.Camera then
                I.Camera.disableThirdPersonOffsetControl('MorrowRead')
                I.Camera.setBaseThirdPersonDistance(shoulder[1])
            end
            camera.setMode(camera.MODE.ThirdPerson)
            camera.setPreferredThirdPersonDistance(shoulder[1])
            camera.setFocalPreferredOffset(util.vector2(shoulder[2],shoulder[3]))
            camera.setExtraYaw(shoulder[4])
            camera.setFieldOfView(math.rad(shoulder[6]))
            camera.instantTransition()
            id='morrowread_hold_one'
        end
        local eq=Actor.getEquipment(self)
        eq[slot.CarriedRight]=inv:find(id)
        eq[slot.CarriedLeft]=id:find('two') and inv:find('morrowread_strap') or nil
        Actor.setEquipment(self,eq)
        Actor.setStance(self,Actor.STANCE.Weapon)
        print('FOLIO_PROOF '..shown)
    end
end}}
""")
        (work/"openmw.cfg").write_text(f'''data="{ROOT/"Morrowind/Data Files"}"
data="{DATA}"
data-local="{patch}"
user-data="{work/"user"}"
content=Morrowind.esm
content=MorrowRead.esp
content=proof.omwscripts
fallback-archive=Morrowind.bsa
skip-menu=1
start=Seyda Neen, Arrille's Tradehouse
no-grab=1
''')
        (work/"settings.cfg").write_text("[Video]\nwindow mode = 2\nresolution x = 960\nresolution y = 600\nframerate limit = 30\n")
        si=subprocess.STARTUPINFO()
        si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow=0
        runlog=OUT/"mesh-openmw.log"
        with runlog.open("wb") as log:
            process=subprocess.Popen([exe,"--replace=config","--config",work,"--no-grab"],cwd=exe.parent,
                                     stdout=log,stderr=subprocess.STDOUT,startupinfo=si,
                                     env={**os.environ,"OPENMW_LOG_LEVEL":"INFO","OPENMW_DECOMPRESS_TEXTURES":"1"})
            rendered=set()
            done=time.monotonic()+85
            try:
                while process.poll() is None and time.monotonic()<done:
                    time.sleep(.10)
                    native=work/"openmw.log"
                    if not native.exists(): continue
                    text=native.read_text(errors="replace")
                    for name in labels:
                        if name in rendered or ("FOLIO_PROOF morrowread_"+name) not in text: continue
                        handle=window_handle(process.pid)
                        if not handle: continue
                        time.sleep(1.50)
                        shots=work/"user/screenshots"
                        before=set(shots.glob("*"))
                        api=ctypes.windll.user32
                        api.PostMessageW(handle,0x100,0x7b,1|(0x58<<16))
                        time.sleep(.08)
                        api.PostMessageW(handle,0x101,0x7b,1|(0x58<<16)|(3<<30))
                        captured=None
                        for _ in range(30):
                            time.sleep(.06)
                            images=set(shots.glob("*"))-before
                            if images:
                                image=max(images,key=lambda x:x.stat().st_mtime)
                                try:
                                    with Image.open(image) as proof:
                                        proof.verify()
                                    captured=image
                                    break
                                except (OSError, SyntaxError):
                                    pass
                        assert captured,name
                        shutil.copyfile(captured,OUT/(name+".png"))
                        rendered.add(name)
                        advance.write_text(str(len(rendered)+1))
                assert process.wait(timeout=2)==0 and len(rendered)==len(labels), (process.returncode,rendered)
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(10)
        print("OpenMW captured all UV and grip proofs", OUT)


if __name__=="__main__":
    main()

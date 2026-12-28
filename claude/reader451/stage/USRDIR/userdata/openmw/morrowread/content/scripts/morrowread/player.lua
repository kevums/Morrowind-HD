local core=require('openmw.core')
local camera=require('openmw.camera')
local I=require('openmw.interfaces')
local self=require('openmw.self')
local Actor=require('openmw.types').Actor
local Player=require('openmw.types').Player
local input=require('openmw.input')
local ambient=require('openmw.ambient')
local storage=require('openmw.storage')
local vfs=require('openmw.vfs')
local epub=require('scripts.morrowread.epub')
local view=require('scripts.morrowread.view')
local typeset=require('scripts.morrowread.typeset')
local util=require('openmw.util')
local anim=require('openmw.animation')
local section=storage.playerSection('MorrowRead')
local folder='morrowread/books/'
local right,left=Actor.EQUIPMENT_SLOT.CarriedRight,Actor.EQUIPMENT_SLOT.CarriedLeft
local state,restoreOnLoad
local closing=0
local closeInput
local cleanupOnLoad=false
local limits={font=5,spread=2,view=3,light=5,hold=2,camera=2,pan=5,tilt=5,distance=5}
local defaults={font=2,spread=2,view=1,light=4,hold=1,camera=1,pan=3,tilt=3,distance=3}
local function prefs()
    local saved=section:get('options') or {}
    local options={}
    for key,n in pairs(limits) do options[key]=math.max(1,math.min(n,tonumber(saved[key]) or defaults[key])) end
    return options
end
local function mark()
    return {chapter=state.book.chapters[state.chapter],offset=state.pages[state.page].offset}
end
local function remember()
    if state and state.book and state.pages then section:set('last/'..state.path,mark()) end
end
local function closeFile()
    if state.file then state.file:close() end
    state.file,state.book,state.pages,state.text,state.job=nil,nil,nil,nil,nil
    state.reflowReturnMode=nil
    state.turn=nil
end
local function releaseReadingPose(old)
    if old.idleSpeed~=nil then
        anim.setSpeed(self,'idle1h',old.idleSpeed)
        old.idleSpeed=nil
    end
end
local function restoreGear(old)
    if not old then return end
    releaseReadingPose(old)
    local eq=Actor.getEquipment(self)
    for _,slot in ipairs({left,right}) do
        local item=old[slot]
        eq[slot]=item and item:isValid() and item or nil
    end
    Actor.setEquipment(self,eq)
    Actor.setStance(self,old.stance)
    if old.looking~=nil then Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,old.looking) end
    if I.Camera then
        I.Camera.enableModeControl('MorrowRead')
        I.Camera.enableStandingPreview('MorrowRead')
        I.Camera.enableHeadBobbing('MorrowRead')
        I.Camera.enableZoom('MorrowRead')
        I.Camera.enableThirdPersonOffsetControl('MorrowRead')
        if old.baseDistance then I.Camera.setBaseThirdPersonDistance(old.baseDistance) end
    end
    if old.distance then camera.setPreferredThirdPersonDistance(old.distance) end
    if old.focal then camera.setFocalPreferredOffset(old.focal) end
    if old.firstOffset then camera.setFirstPersonOffset(old.firstOffset) end
    if old.fov then camera.setFieldOfView(old.fov) end
    if old.extraPitch then camera.setExtraPitch(old.extraPitch) end
    if old.extraYaw then camera.setExtraYaw(old.extraYaw) end
    if old.camera then camera.setMode(old.camera) end
    if old.hud~=nil then I.UI.setHudVisibility(old.hud) end
end
local function resetLook(s)
    s.lookYaw,s.lookPitch=0,0
end
local function cameraFrame(s)
    local free=s.o.camera==2
    local reading=free and s.mode=='read'
    local accept=reading and s.old.looking or false
    if accept and s.lookActive then
        -- Mechanics exposes the native turn request before substituting Lua
        -- controls. This includes mouse, mapped pad and the PS3 Move gyro's
        -- separate direct player.yaw/pitch path, with normal gain/inversion.
        s.lookYaw=(s.lookYaw+self.controls.yawChange+math.pi)%(2*math.pi)-math.pi
        s.lookPitch=util.clamp(s.lookPitch+self.controls.pitchChange,-1.30,1.30)
    end
    self.controls.yawChange=0
    self.controls.pitchChange=0
    if accept~=s.lookActive then
        Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,accept)
        s.lookActive=accept
    end
    -- Keep the printed menus in sight even after looking completely away.
    -- Resuming returns to the same direction in the live world.
    local pan=free and s.o.pan-3 or 0
    local tilt=free and s.o.tilt-3 or 0
    local depth=free and s.o.distance-3 or 0
    local shoulder=s.o.view==2
    local yaw=(shoulder and -0.62 or s.old.extraYaw)+pan*0.045+(reading and s.lookYaw or 0)
    local shoulderPitch=s.o.spread==1 and 0.46 or 0.66
    local pitch=(shoulder and shoulderPitch or s.old.extraPitch)+tilt*0.040+(reading and s.lookPitch or 0)
    -- Stock OpenMW clears these camera-relative offsets each update. Only
    -- the eye moves; the equipped item, character and spine stay in place.
    camera.setExtraYaw(yaw)
    camera.setExtraPitch(pitch)
    if shoulder then
        local off=util.vector2(21+pan*1.4,-2-tilt)
        if camera.getFocalPreferredOffset()~=off or (s.shoulderSettle or 0)>0 then
            s.shoulderSettle=math.max(0,(s.shoulderSettle or 0)-1)
            camera.setFocalPreferredOffset(off)
            camera.instantTransition()
        end
    else
        camera.setFirstPersonOffset(s.old.firstOffset+util.vector3(pan*1.4,-depth*2.4,-tilt))
    end
end
local function close(trigger)
    if not state then return end
    remember()
    closeFile()
    view.close()
    local old=state.old
    state=nil
    closing=3
    closeInput=trigger
    restoreGear(old)
    ambient.playSound('book close')
end
local function equip(turn)
    if state.poseDelay and state.poseDelay>0 then return end
    local grip=state.o.hold==1 and 'one' or 'two'
    local close=state.o.view==3
    local id
    if state.o.spread==1 then
        id=(turn and 'morrowread_st_' or 'morrowread_s_')..(close and 'c_' or '')..grip
        if turn then id=id..(turn==1 and '_next' or '_prev') end
    elseif turn then id='morrowread_turn_'..(close and 'close_' or '')..grip..(turn==1 and '_next' or '_prev')
    else id=(close and 'morrowread_close_' or 'morrowread_hold_')..grip end
    local item=Actor.inventory(self):find(id)
    if not item then return end
    local eq=Actor.getEquipment(self)
    local strap=state.o.hold==2 and Actor.inventory(self):find('morrowread_strap') or nil
    if state.o.hold==2 and not strap then return end
    eq[right],eq[left]=item,strap
    Actor.setEquipment(self,eq)
    Actor.setStance(self,Actor.STANCE.Weapon)
    state.equipped=true
    state.waitingForDraw=Actor.getStance(self)~=Actor.STANCE.Weapon
    state.attachmentFrames=0
end
local function setView()
    local shoulder=state.o.view==2
    local mode=shoulder and camera.MODE.ThirdPerson or camera.MODE.FirstPerson
    local distance=shoulder and (state.o.camera==2 and 2+(state.o.distance-3)*3.5 or 2) or 0
    distance=math.max(0,distance)
    releaseReadingPose(state.old)
    if I.Camera then
        if shoulder then
            I.Camera.disableThirdPersonOffsetControl('MorrowRead')
            I.Camera.setBaseThirdPersonDistance(distance)
        else
            I.Camera.enableThirdPersonOffsetControl('MorrowRead')
            if state.old.baseDistance then I.Camera.setBaseThirdPersonDistance(state.old.baseDistance) end
        end
    end
    if shoulder then
        camera.setFocalPreferredOffset(util.vector2(21,-2))
        camera.setPreferredThirdPersonDistance(distance)
        camera.setFieldOfView(math.min(state.old.fov,math.rad(63))+(state.o.camera==2 and (state.o.distance-3)*0.045 or 0))
        state.shoulderSettle=4
    else
        camera.setFieldOfView(state.old.fov)
        camera.setExtraPitch(state.old.extraPitch)
        camera.setExtraYaw(state.old.extraYaw)
    end
    state.equipped=false
    if camera.getMode()~=mode then
        -- Switching camera rebuilds the first-person skeleton. Let it finish
        -- before drawing, otherwise the equipped model can remain invisible.
        Actor.setStance(self,Actor.STANCE.Nothing)
        state.poseDelay=0.18
        state.equipped=false
        camera.setMode(mode)
    end
end
local function list()
    remember()
    closeFile()
    state.mode,state.index,state.files='library',1,{}
    for path in vfs.pathsWithPrefix(folder) do
        if path:lower():match('%.epub$') then state.files[#state.files+1]=path end
    end
    table.sort(state.files)
end
local labels={'Resume reading','Library','Set bookmark','Go to bookmark','Pages','View','Hold','Font','Brightness','Camera'}
local function options()
    local o=state.o
    local values={[5]=o.spread==2 and 'Two' or 'One',[6]=({'In hand','Over shoulder','Close'})[o.view],
        [7]=o.hold==2 and 'Two hands' or 'One hand',[8]=o.font..' / 5',[9]=o.light..' / 5',
        [10]=o.camera==2 and 'Free' or 'Locked'}
    local result={}
    for i,label in ipairs(labels) do result[i]=label..(values[i] and '  ·  '..values[i] or '') end
    if o.camera==2 then
        for i,key in ipairs({'pan','tilt','distance'}) do
            result[10+i]=({'Pan','Tilt','Distance'})[i]..'  ·  '..o[key]..' / 5'
        end
    end
    result[#result+1]='Put away'
    return result
end
local function draw()
    local s=state
    if not s then return end
    if s.mode=='read' then view.reading(s)
    else view.menu(s,s.mode=='library' and s.files or s.mode=='options' and options() or {}) end
end
local function openReader()
    if state then return end
    closing,closeInput=0,nil
    local eq=Actor.getEquipment(self)
    state={old={[left]=eq[left],[right]=eq[right],stance=Actor.getStance(self),
        camera=camera.getMode(),distance=camera.getThirdPersonDistance(),
        baseDistance=I.Camera and I.Camera.getBaseThirdPersonDistance(),
        focal=camera.getFocalPreferredOffset(),fov=camera.getFieldOfView(),
        extraPitch=camera.getExtraPitch(),extraYaw=camera.getExtraYaw(),firstOffset=camera.getFirstPersonOffset(),
        looking=Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking),hud=I.UI.isHudVisible()},o=prefs(),settle=0.30}
    resetLook(state)
    Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,false)
    if I.Camera then
        I.Camera.disableModeControl('MorrowRead')
        I.Camera.disableStandingPreview('MorrowRead')
        I.Camera.disableHeadBobbing('MorrowRead')
        I.Camera.disableZoom('MorrowRead')
    end
    view.open()
    I.UI.setMode()
    I.UI.setHudVisibility(false)
    setView()
    I.Controls.overrideUiControls(true)
    I.Controls.overrideCombatControls(true)
    I.Controls.overrideMovementControls(true)
    self.controls.movement=0; self.controls.sideMovement=0; self.controls.jump=false
    self.controls.use=self.ATTACK_TYPE.NoAttack
    equip()
    list()
    draw()
    ambient.playSound('book open')
end
local function job(fn,keepPrintedSpread)
    state.mode='loading'
    state.job=coroutine.create(function()
        local count=0
        local function tick()
            count=count+1
            if count>=3 then count=0; coroutine.yield() end
        end
        fn(tick)
    end)
    if not keepPrintedSpread then draw() end
end
local function layout(offset,tick)
    local s=state
    local g=view.geometry(s.o)
    s.pages=typeset.paginate(s.text,g,s.heading,tick)
    local p=1
    while p<#s.pages and s.pages[p+1].offset<=offset do p=p+1 end
    s.page=1+math.floor((p-1)/s.o.spread)*s.o.spread
    s.mode='read'
    remember()
end
local function loadChapter(index,offset,tick)
    state.chapter=index
    state.pages=nil
    state.text,state.heading=epub.chapter(state.book,index,tick)
    layout(offset,tick)
end
local function seekMark(point,tick)
    local ix=1
    if point then
        for i,name in ipairs(state.book.chapters) do if name==point.chapter then ix=i; break end end
    end
    loadChapter(ix,point and tonumber(point.offset) or 1,tick)
end
local function openFile(path)
    closeFile()
    state.path=path
    job(function(tick)
        state.file=assert(vfs.open(path))
        state.book=epub.open(state.file,tick)
        seekMark(section:get('last/'..path),tick)
    end)
end
local function pageTurn(dir)
    local s=state
    if s.turn then return end
    local p=s.page+dir*s.o.spread
    local index=s.chapter+dir
    if (p<1 or p>#s.pages) and (index<1 or index>#s.book.chapters) then return end
    local outgoing=dir==1 and math.min(#s.pages,s.page+s.o.spread-1) or s.page
    local face=view.page(s,outgoing)
    local function begin(target)
        local incoming=dir==1 and target or math.min(#s.pages,target+s.o.spread-1)
        s.turn={time=0,dir=dir,page=target,back=view.page(s,incoming)}
        view.turn(face,s.o.light)
        equip(dir)
    end
    if p<1 or p>#s.pages then
        job(function(tick)
            loadChapter(index,dir<0 and math.huge or 1,tick)
            begin(s.page)
        end,true)
    else begin(p) end
    ambient.playSound(dir>0 and 'book page2' or 'book page')
end
local function selectOption(dir)
    local i=state.index
    if i==1 then state.mode='read'
    elseif i==2 then list()
    elseif i==3 then section:set('bookmark/'..state.path,mark()); state.notice='Bookmark saved'
    elseif i==4 then
        local point=section:get('bookmark/'..state.path)
        if point then job(function(tick) seekMark(point,tick) end); return end
        state.notice='No bookmark in this book yet'
    elseif i==(state.o.camera==2 and 14 or 11) then close('select'); return
    else
        local key=({'spread','view','hold','font','light','camera','pan','tilt','distance'})[i-4]
        local offset=state.pages[state.page].offset
        state.o[key]=1+(state.o[key]-1+dir)%limits[key]
        section:set('options',state.o)
        if key=='camera' then resetLook(state) end
        if key=='distance' or key=='camera' then
            if state.o.view==2 then setView() end
        elseif key=='view' then resetLook(state); setView() end
        if key=='hold' or key=='spread' then equip() end
        if key=='spread' or key=='font' or key=='view' or key=='hold' then
            state.reflowReturnMode='options'
            job(function(tick)
                layout(offset,tick)
                state.mode=state.reflowReturnMode
                state.reflowReturnMode=nil
            end)
            return
        end
    end
    draw()
end
local function action(key)
    if not state or not key then return end
    if state.settle>0 or state.turn then return false end
    state.notice=nil
    local mode=state.mode
    if key=='back' then
        if mode=='options' then state.mode='read'
        elseif mode=='loading' and state.reflowReturnMode then
            state.reflowReturnMode='read'
            return false
        elseif mode=='loading' or mode=='error' then list()
        else close('back'); return false end
    elseif mode=='read' then
        if key=='select' then state.mode='options'; state.index=1
        else pageTurn((key=='prev' or key=='up') and -1 or 1); return false end
    elseif mode=='options' or mode=='library' then
        if key=='select' then
            if mode=='options' then selectOption(1)
            elseif state.files[state.index] then openFile(state.files[state.index]) end
            return false
        elseif mode=='options' and (key=='prev' or key=='next') and state.index>=5 and state.index<=(state.o.camera==2 and 13 or 10) then
            selectOption(key=='prev' and -1 or 1); return false
        else
            local n=mode=='options' and (state.o.camera==2 and 14 or 11) or #state.files
            if n>0 then state.index=1+(state.index-1+((key=='up' or key=='prev') and -1 or 1))%n end
        end
    end
    draw()
    return false
end
local b=input.CONTROLLER_BUTTON
local buttons={[b.A]='select',[b.B]='back',[b.X]='down',[b.Y]='up',[b.DPadUp]='up',[b.DPadDown]='down',
    [b.DPadLeft]='prev',[b.DPadRight]='next',[b.LeftShoulder]='prev',[b.RightShoulder]='next'}
local k=input.KEY
local keys={[k.Enter]='select',[k.Escape]='back',[k.UpArrow]='up',[k.DownArrow]='down',
    [k.LeftArrow]='prev',[k.RightArrow]='next',[k.PageUp]='prev',[k.PageDown]='next'}
local function frame(dt)
    if closing>0 then
        -- Circle is also the engine Inventory trigger. Its queued callback
        -- can follow this script's button handler, including after release.
        -- Keep ownership through release and two subsequent dispatches.
        local held=closeInput and (input.isControllerButtonPressed(closeInput=='back' and b.B or b.A)
            or input.isKeyPressed(closeInput=='back' and k.Escape or k.Enter))
        closing=held and 3 or closing-1
        if closing==0 then
            closeInput=nil
            I.Controls.overrideUiControls(false)
            I.Controls.overrideCombatControls(false)
            I.Controls.overrideMovementControls(false)
            core.sendGlobalEvent('MorrowReadCleanup',self)
        end
    end
    if restoreOnLoad then view.close(); restoreGear(restoreOnLoad); restoreOnLoad=nil; cleanupOnLoad=true end
    if cleanupOnLoad then core.sendGlobalEvent('MorrowReadCleanup',self); cleanupOnLoad=false end
    local s=state
    if not s then return end
    s.settle=math.max(0,s.settle-dt)
    if Actor.isDead(self) or (s.settle==0 and I.UI.getMode()) then close(); return end
    if s.poseDelay then s.poseDelay=math.max(0,s.poseDelay-dt) end
    if not s.equipped then equip() end
    if s.equipped and s.waitingForDraw then
        -- The engine may reject a stance request while the old skeleton is
        -- finishing its sheathing animation. Retry only the stance request.
        Actor.setStance(self,Actor.STANCE.Weapon)
        if Actor.getStance(self)==Actor.STANCE.Weapon then
            s.waitingForDraw=false
            s.attachmentFrames=0
        end
    end
    if s.attachmentFrames then
        s.attachmentFrames=s.attachmentFrames+1
        if s.attachmentFrames==2 or s.attachmentFrames==6 then view.syncAttachment() end
        if s.attachmentFrames>=6 then s.attachmentFrames=nil end
    end
    if s.equipped and s.old.idleSpeed==nil and anim.getActiveGroup(self,anim.BONE_GROUP.RightArm)=='idle1h' then
        -- Hold the hand steady at the beginning of its drawn-weapon idle.
        -- NPCs, seated legs, the paper turn and the game clock keep animating.
        local speed=anim.getSpeed(self,'idle1h')
        if speed~=nil then s.old.idleSpeed=speed; anim.setSpeed(self,'idle1h',0) end
    end
    cameraFrame(s)
    if s.job then
        local ok,err=coroutine.resume(s.job)
        if not ok then
            closeFile()
            s.error='Unable to read this EPUB.\n'..tostring(err):gsub('^.-:%d+: ','')
            s.mode='error'; draw()
        elseif coroutine.status(s.job)=='dead' then s.job=nil; if not s.turn then draw() end end
    elseif s.turn then
        local t=s.turn
        t.time=math.min(1,t.time+dt/0.38)
        if t.time>=0.5 and not t.flipped then
            t.flipped=true
            s.page=t.page
            view.turn(t.back,s.o.light)
            remember(); draw()
        end
        if t.time==1 then s.turn=nil; equip() end
    end
end
return {
    interfaceName='MorrowRead',
    interface={version=1,isOpen=function() return state~=nil or closing>0 end},
    eventHandlers={
        MorrowReadOpen=openReader,
        UiModeChanged=function(data)
            if not state and data.newMode=='Book' and data.arg and data.arg.recordId=='morrowread' then
                core.sendGlobalEvent('MorrowReadUse',self)
            end
        end,
    },
    engineHandlers={
        onInit=function() core.sendGlobalEvent('MorrowReadReady',self) end,
        onLoad=function(data)
            restoreOnLoad=data and data.held
            cleanupOnLoad=data and data.cleanup or false
            core.sendGlobalEvent('MorrowReadReady',self)
        end,
        onSave=function() return state and {held=state.old} or {cleanup=closing>0} end,
        onFrame=frame,
        onControllerButtonPress=function(id) return action(buttons[id]) end,
        onKeyPress=function(event) return action(keys[event.code]) end,
    },
}

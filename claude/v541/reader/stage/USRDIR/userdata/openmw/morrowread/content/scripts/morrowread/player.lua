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
local find=require('scripts.morrowread.find')
local util=require('openmw.util')
local anim=require('openmw.animation')
local section=storage.playerSection('MorrowRead')
local folder='morrowread/books/'
local right,left=Actor.EQUIPMENT_SLOT.CarriedRight,Actor.EQUIPMENT_SLOT.CarriedLeft
local state,restoreOnLoad
local closing=0
local closeInput
local cleanupOnLoad=false
local limits={font=5,spread=2,view=3,light=5,hold=2,camera=2,pan=5,tilt=5,distance=5,triggers=2}
local defaults={font=2,spread=2,view=1,light=4,hold=1,camera=1,pan=3,tilt=3,distance=3,triggers=1}
-- PS3 (v4.53): trigger page turns. A trigger must be released before it turns a page (also when the
-- reader opens, so the press that opened it does not turn one).
local triggerHeld={prev=true,next=true}
local activateHeld=true
-- PS3 (v4.57): Move Triangle / Square, as edges (see pollMoveButtons).
local moveHeld={triangle=true,square=true}
-- PS3 (v4.69): the last text searched for, kept while the game runs.
local lastQuery=''
local SEARCH_BUDGET=0.007
local CACHE_LIMIT=1536*1024
local SEP=view.separator
local function moveProfile()
    local ok,move=pcall(Player.getControlSwitch,self,'ps3moveprofile')
    return (ok and move) and true or false
end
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
    -- PS3 (v4.69): search state belongs to the open book.
    state.searching,state.loadingText=nil,nil
    state.lowered,state.loweredBytes=nil,0
    state.find.hit,state.find.hitQuery,state.find.banner=nil,nil,nil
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
    -- Only for saves made with the book open before 5.41, which had it off.
    if old.looking then Player.setControlSwitch(self,Player.CONTROL_SWITCH.Looking,true) end
    if old.viewSwitch~=nil then Player.setControlSwitch(self,Player.CONTROL_SWITCH.ViewMode,old.viewSwitch) end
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
-- PS3 (5.41): R3 while standing: the right stick turns the reader with the book, R3 again locks the direction. A seat has its own (L3).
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
    if accept and s.lookActive then
        -- Mechanics exposes the native turn request before substituting Lua
        -- controls. This includes mouse, mapped pad and the PS3 Move gyro's
        -- separate direct player.yaw/pitch path, with normal gain/inversion.
        s.lookYaw=(s.lookYaw+self.controls.yawChange+math.pi)%(2*math.pi)-math.pi
        s.lookPitch=util.clamp(s.lookPitch+self.controls.pitchChange,-1.30,1.30)
    end
    self.controls.yawChange=0
    self.controls.pitchChange=0
    -- PS3 (v4.69): Sitting on Chairs seat adjustment (L3, then the left stick) turns the seated reader.
    local seat=I.SittingOnChairs
    if seat and seat.turnRate then self.controls.yawChange=seat.turnRate()*dt end
    if s.turning then self.controls.yawChange=turnRate()*dt end
    -- PS3 (5.41): the engine's Looking switch is left alone: switching it off turns the player to north.
    s.lookActive=accept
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
    state.propId=id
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
-- PS3 (v4.69): reading options are rows with ids; Find text, Find next (after a hit) and Find page added.
local rowLabels={resume='Resume reading',library='Library',setmark='Set bookmark',gomark='Go to bookmark',
    findtext='Find text',findnext='Find next',findpage='Find page',spread='Pages',view='View',hold='Hold',
    font='Font',light='Brightness',triggers='Trigger page turns',camera='Camera',pan='Pan',tilt='Tilt',
    distance='Distance',close='Put away'}
local valueRows={spread=true,view=true,hold=true,font=true,light=true,triggers=true,camera=true,pan=true,
    tilt=true,distance=true}
local function optionRows()
    local rows={'resume','library','setmark','gomark','findtext'}
    if state.find.hit then rows[#rows+1]='findnext' end
    for _,id in ipairs({'findpage','spread','view','hold','font','light','triggers','camera'}) do rows[#rows+1]=id end
    if state.o.camera==2 then
        for _,id in ipairs({'pan','tilt','distance'}) do rows[#rows+1]=id end
    end
    rows[#rows+1]='close'
    state.rows=rows
    return rows
end
local function rowIndex(id)
    for i,row in ipairs(optionRows()) do if row==id then return i end end
    return 1
end
local function rowValue(id)
    local o=state.o
    if id=='spread' then return o.spread==2 and 'Two' or 'One'
    elseif id=='view' then return ({'In hand','Over shoulder','Close'})[o.view]
    elseif id=='hold' then return o.hold==2 and 'Two hands' or 'One hand'
    elseif id=='triggers' then return o.triggers==1 and 'On' or 'Off'
    elseif id=='camera' then return o.camera==2 and 'Free' or 'Locked'
    elseif id=='findnext' then return '“'..state.find.hitQuery..'”'
    elseif valueRows[id] then return o[id]..' / 5' end
end
local function options()
    local result={}
    for i,id in ipairs(optionRows()) do
        local value=rowValue(id)
        result[i]=rowLabels[id]..(value and SEP..value or '')
    end
    return result
end
-- PS3 (v4.69): Find page rows. Page numbers count within a section, as printed at the foot of each page.
local function findPageRows()
    local rows={}
    if #state.book.chapters>1 then rows[#rows+1]='section' end
    rows[#rows+1]='page'
    rows[#rows+1]='go'
    state.rows=rows
    return rows
end
local function findPageEntries()
    local g=state.go
    local result={}
    for i,id in ipairs(findPageRows()) do
        if id=='section' then result[i]='Section'..SEP..g.chapter..' / '..#state.book.chapters
        elseif id=='page' then result[i]='Page'..SEP..g.page..(g.chapter==state.chapter and ' / '..#state.pages or '')
        else result[i]='Go to page' end
    end
    return result
end
local function draw()
    local s=state
    if not s then return end
    if s.mode=='read' then view.reading(s)
    elseif s.mode=='findtext' then view.findText(s)
    else
        view.menu(s,s.mode=='library' and s.files or s.mode=='options' and options()
            or s.mode=='findpage' and findPageEntries() or {})
    end
end
local function openReader()
    if state then return end
    closing,closeInput=0,nil
    triggerHeld.prev,triggerHeld.next=true,true
    activateHeld=true
    moveHeld.triangle,moveHeld.square=true,true
    local eq=Actor.getEquipment(self)
    state={move=moveProfile(),old={[left]=eq[left],[right]=eq[right],stance=Actor.getStance(self),
        viewSwitch=Player.getControlSwitch(self,Player.CONTROL_SWITCH.ViewMode),
        camera=camera.getMode(),distance=camera.getThirdPersonDistance(),
        baseDistance=I.Camera and I.Camera.getBaseThirdPersonDistance(),
        focal=camera.getFocalPreferredOffset(),fov=camera.getFieldOfView(),
        extraPitch=camera.getExtraPitch(),extraYaw=camera.getExtraYaw(),firstOffset=camera.getFirstPersonOffset(),
        looking=Player.getControlSwitch(self,Player.CONTROL_SWITCH.Looking),hud=I.UI.isHudVisible()},o=prefs(),settle=0.30,
        find={query=lastQuery,row=1,col=1}}
    resetLook(state)
    -- PS3 (v4.57): Nav Circle / off-hand Circle switch the view natively unless this is off.
    Player.setControlSwitch(self,Player.CONTROL_SWITCH.ViewMode,false)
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
-- PS3 (v4.69): with a budget (seconds), the job yields once that much real time has passed in a frame
-- instead of every third step, so a search over many sections finishes sooner without long frames.
local function job(fn,keepPrintedSpread,budget)
    state.mode='loading'
    state.job=coroutine.create(function()
        local count=0
        local slice=core.getRealTime()
        local function tick()
            if budget then
                if core.getRealTime()-slice>=budget then
                    coroutine.yield()
                    slice=core.getRealTime()
                end
            else
                count=count+1
                if count>=3 then count=0; coroutine.yield() end
            end
        end
        fn(tick)
    end)
    if not keepPrintedSpread then draw() end
end
local function layout(offset,tick)
    local s=state
    local g=view.geometry(s.o)
    s.pages=typeset.paginate(s.text,g,s.heading,tick)
    s.page=find.spreadStart(find.pageAt(s.pages,offset),s.o.spread)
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
    s.find.banner=nil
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
    -- The game's own page sounds, as the book window plays them: 'book page2' (Fx\item\bookpag2.wav)
    -- forward, 'book page' (Fx\item\bookpag1.wav) back.
    ambient.playSound(dir>0 and 'book page2' or 'book page')
end
-- PS3 (v4.69): Find text. Section texts are lowered once and kept (up to CACHE_LIMIT bytes) while the book is open.
local function loweredSection(c,tick)
    local s=state
    s.lowered=s.lowered or {}
    if s.lowered[c] then return s.lowered[c] end
    local text=(c==s.chapter and s.text) or epub.chapter(s.book,c,tick)
    local low=text:lower()
    if (s.loweredBytes or 0)+#low<=CACHE_LIMIT then
        s.lowered[c]=low
        s.loweredBytes=(s.loweredBytes or 0)+#low
    end
    return low
end
-- Is the last hit on the spread being shown?
local function hitShown()
    local s=state
    local h=s.find.hit
    if not h or h.chapter~=s.chapter or not s.pages then return false end
    return find.spreadStart(find.pageAt(s.pages,h.offset),s.o.spread)==s.page
end
-- Search from the shown page, or just after the hit when the same text is searched again. Every section is
-- scanned once, wrapping round to the start; the last step scans the first section before the start point.
local function search(query,returnMode)
    local s=state
    local f=s.find
    if find.blank(query) then s.notice='Type something to find'; return false end
    lastQuery=query
    local pattern=find.pattern(query,false)
    local again=f.hit~=nil and f.hitQuery==query and hitShown()
    local previous=again and f.hit.offset or nil
    local start=again and f.hit.offset+1 or s.pages[s.page].offset
    local from,n=s.chapter,#s.book.chapters
    s.searching,s.searchReturn,s.searchQuery='scan',returnMode,query
    s.loadingText='Searching…'
    job(function(tick)
        for step=0,n do
            local c=(from-1+step)%n+1
            if n>1 then
                s.loadingText='Searching section '..c..' of '..n
                draw()
            end
            local a=find.search(loweredSection(c,tick),pattern,step==0 and start or 1)
            if a and step==n and a>=start then a=nil end
            if a then
                s.searching='load'
                s.loadingText=nil
                f.hit,f.hitQuery={chapter=c,offset=a},query
                f.banner=(previous==a and c==from) and 'Only match' or from-1+step>=n and 'Found from the start'
                    or 'Found'
                if c~=s.chapter then loadChapter(c,a,tick)
                else
                    s.page=find.spreadStart(find.pageAt(s.pages,a),s.o.spread)
                    s.mode='read'
                    remember()
                end
                s.searching=nil
                ambient.playSound('book page2')
                return
            end
            tick()
        end
        s.searching,s.loadingText=nil,nil
        s.mode=returnMode
        s.notice='No match for “'..query..'”'
    end,false,SEARCH_BUDGET)
end
local function typeInto(ch)
    local f=state.find
    if #f.query<find.maxQuery then f.query=f.query..ch
    else state.notice='That is as long as a search can be' end
end
local function findTextSelect()
    local f=state.find
    local cell=find.cell(f)
    if cell=='Space' then typeInto(' ')
    elseif cell=='Delete' then f.query=f.query:sub(1,-2)
    elseif cell=='Clear' then f.query=''
    elseif cell=='Find' then search(f.query,'findtext')
    else typeInto(cell) end
end
local function openFindText()
    local s=state
    s.optionsIndex=s.index
    s.mode='findtext'
    if s.find.query~='' then find.place(s.find,'Find') else s.find.row,s.find.col=1,1 end
end
-- PS3 (v4.69): Find page.
local function openFindPage()
    local s=state
    s.optionsIndex=s.index
    s.go={chapter=s.chapter,page=s.page}
    s.mode='findpage'
    s.index=1
end
local function goStep(id,delta)
    local s=state
    local g=s.go
    if id=='section' then
        local n=#s.book.chapters
        if math.abs(delta)==1 then g.chapter=1+(g.chapter-1+delta)%n
        else g.chapter=math.max(1,math.min(n,g.chapter+delta)) end
        g.page=g.chapter==s.chapter and s.page or 1
    elseif id=='page' then
        local known=g.chapter==s.chapter
        local max=known and #s.pages or 999
        if known and math.abs(delta)==1 then g.page=1+(g.page-1+delta)%max
        else g.page=math.max(1,math.min(max,g.page+delta)) end
    end
end
local function goToPage()
    local s=state
    local g=s.go
    if g.chapter==s.chapter then
        s.page=find.spreadStart(math.max(1,math.min(#s.pages,g.page)),s.o.spread)
        s.mode='read'
        remember()
        ambient.playSound('book page2')
        return
    end
    job(function(tick)
        loadChapter(g.chapter,1,tick)
        s.page=find.spreadStart(math.min(#s.pages,g.page),s.o.spread)
        remember()
        ambient.playSound('book page2')
    end)
end
local function selectOption(dir)
    local id=optionRows()[state.index]
    if id=='resume' then state.mode='read'
    elseif id=='library' then list()
    elseif id=='setmark' then section:set('bookmark/'..state.path,mark()); state.notice='Bookmark saved'
    elseif id=='gomark' then
        local point=section:get('bookmark/'..state.path)
        if point then job(function(tick) seekMark(point,tick) end); return end
        state.notice='No bookmark in this book yet'
    elseif id=='findtext' then openFindText()
    elseif id=='findnext' then search(state.find.hitQuery,'options'); return
    elseif id=='findpage' then openFindPage()
    elseif id=='close' then close('select'); return
    elseif valueRows[id] then
        local key=id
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
-- PS3 (v4.69): raw keys keep Triangle / Square and L1 / R1 apart; each mode decides what they do.
local function normalize(key,mode)
    if key=='triangle' or key=='square' then
        -- On a DualShock, Triangle adds a space and Square deletes while typing (as on the system keyboard).
        if mode=='findtext' and not state.move then return key=='triangle' and 'space' or 'delete' end
        return key=='triangle' and 'up' or 'down'
    end
    if (key=='prevfast' or key=='nextfast') and mode~='findpage' then return key=='prevfast' and 'prev' or 'next' end
    if key=='delete' and mode~='findtext' then return nil end
    return key
end
local repeatable={prev=true,next=true,up=true,down=true,prevfast=true,nextfast=true,delete=true}
local function findMode(mode) return mode=='findtext' or mode=='findpage' end
local function action(raw,repeating)
    if not state or not raw then return end
    if state.settle>0 or state.turn then return false end
    local mode=state.mode
    local key=normalize(raw,mode)
    if not key then return false end
    if not repeating then state.rep=findMode(mode) and repeatable[key] and {raw=raw,t=0,n=0} or nil end
    state.notice=nil
    if key=='back' then
        if mode=='options' then state.mode='read'
        elseif findMode(mode) then state.mode='options'; state.index=state.optionsIndex or 1
        elseif mode=='loading' and state.searching=='scan' then
            -- Stop a search. Nothing it read is in use yet (zip.read seeks before every member).
            state.job,state.searching,state.loadingText=nil,nil,nil
            state.mode=state.searchReturn or 'findtext'
        elseif mode=='loading' and state.searching then return false
        elseif mode=='loading' and state.reflowReturnMode then
            state.reflowReturnMode='read'
            return false
        elseif mode=='loading' or mode=='error' then list()
        else close('back'); return false end
    elseif mode=='read' then
        if key=='select' then
            state.mode='options'
            state.index=hitShown() and rowIndex('findnext') or 1
        else pageTurn((key=='prev' or key=='up') and -1 or 1); return false end
    elseif mode=='findtext' then
        if key=='select' then findTextSelect()
        elseif key=='space' then typeInto(' ')
        elseif key=='delete' then state.find.query=state.find.query:sub(1,-2)
        elseif key=='prev' or key=='next' or key=='up' or key=='down' then find.move(state.find,key) end
    elseif mode=='findpage' then
        local rows=findPageRows()
        local id=rows[state.index]
        if key=='select' then goToPage()
        elseif key=='up' or key=='down' then state.index=1+(state.index-1+(key=='up' and -1 or 1))%#rows
        elseif id~='go' then
            local step=(key=='prevfast' or key=='nextfast') and 10 or 1
            -- Holding Left / Right on the page row speeds up to ten pages a step.
            if repeating and id=='page' and state.rep and state.rep.n>=10 then step=10 end
            goStep(id,(key=='prev' or key=='prevfast') and -step or step)
        end
    elseif mode=='options' or mode=='library' then
        local rows=mode=='options' and optionRows()
        if key=='select' then
            if mode=='options' then selectOption(1)
            elseif state.files[state.index] then openFile(state.files[state.index]) end
            return false
        elseif mode=='options' and (key=='prev' or key=='next') and valueRows[rows[state.index]] then
            selectOption(key=='prev' and -1 or 1); return false
        else
            local n=mode=='options' and #rows or #state.files
            if n>0 then state.index=1+(state.index-1+((key=='up' or key=='prev') and -1 or 1))%n end
        end
    end
    draw()
    return false
end
-- PS3 (v4.53): the triggers of the controller configuration in use turn pages (left back, right forward)
-- when "Trigger page turns" is on; in the library and options they step like Left / Right.
local triggerAxes={prev=input.CONTROLLER_AXIS.TriggerLeft,next=input.CONTROLLER_AXIS.TriggerRight}
local function triggerKey(key)
    if not state then return nil end
    local mode=state.mode
    -- PS3 (v4.69): with Move, the triggers step through the letters and change Find page values.
    if state.move and findMode(mode) then return key end
    -- PS3 (v4.57): Move has no Up / Down. In the library and options the triggers move the cursor
    -- (Left / Right would change the option under it and trap it); the Move button changes an option.
    if state.move and mode~='read' then return key=='prev' and 'up' or 'down' end
    if state.o.triggers==1 then return key end
end
local function pollTriggers()
    for key,axis in pairs(triggerAxes) do
        local value=input.getAxisValue(axis)
        if triggerHeld[key] then
            if value<0.3 then triggerHeld[key]=false end
        elseif value>=0.6 then
            triggerHeld[key]=true
            local mapped=triggerKey(key)
            if mapped then action(mapped) end
        end
    end
end
local b=input.CONTROLLER_BUTTON
local buttons={[b.A]='select',[b.B]='back',[b.X]='square',[b.Y]='triangle',[b.DPadUp]='up',[b.DPadDown]='down',
    [b.DPadLeft]='prev',[b.DPadRight]='next',[b.LeftShoulder]='prevfast',[b.RightShoulder]='nextfast'}
local k=input.KEY
local keys={[k.Enter]='select',[k.Escape]='back',[k.UpArrow]='up',[k.DownArrow]='down',
    [k.LeftArrow]='prev',[k.RightArrow]='next',[k.PageUp]='prevfast',[k.PageDown]='nextfast',[k.Backspace]='delete'}
-- PS3 (v4.69): in Find text a keyboard types directly and Enter searches.
local function keyPress(event)
    local s=state
    if s and s.mode=='findtext' and s.settle==0 and not s.turn then
        if event.code==k.Enter then
            s.notice=nil
            if search(s.find.query,'findtext')==false then draw() end
            return false
        end
        local ch=event.symbol
        if event.code~=k.Backspace and find.typeable(ch) then
            s.notice=nil
            typeInto(ch:upper())
            draw()
            return false
        end
    end
    return action(keys[event.code])
end
-- PS3 (v4.54): with Move + Nav or Two Move the Move button (Activate) chooses like Cross: a book in the
-- library, the reading options on a page and an option. A DualShock 3 chooses with Cross alone.
local function pollActivate()
    local held=(state and state.move and input.isActionPressed(input.ACTION.Activate)) or false
    if held and not activateHeld and state then
        activateHeld=true
        action('select')
        return
    end
    activateHeld=held
end
-- PS3 (v4.57): Move Triangle / Square (ready magic / ready weapon, which the reader's combat override already
-- suppresses) browse like Up / Down and turn pages back / forward, as Triangle / Square do on a gamepad.
local moveButtons={triangle=input.ACTION.ToggleSpell,square=input.ACTION.ToggleWeapon}
local function pollMoveButtons()
    for key,id in pairs(moveButtons) do
        local held=(state and state.move and input.isActionPressed(id)) or false
        if held and not moveHeld[key] then
            moveHeld[key]=true
            action(key)
            if not state then return end
        else moveHeld[key]=held end
    end
end
-- PS3 (v4.57): native Move gameplay buttons reach Lua only as executed actions. Move Circle (Inventory, kept
-- closed by overrideUiControls) returns like Circle; Navigation D-pad Left / Right (weapon cycling) turns pages and
-- Up / Down (spell cycling) browses. The engine still cycles the weapon; frame() puts the folio back.
local moveActionKeys={[input.ACTION.Inventory]='back',[input.ACTION.CycleWeaponLeft]='prev',
    [input.ACTION.CycleWeaponRight]='next',[input.ACTION.CycleSpellLeft]='up',[input.ACTION.CycleSpellRight]='down'}
local function inputAction(id)
    if state and state.move and moveActionKeys[id] then action(moveActionKeys[id]) end
end
-- PS3 (v4.69): hold to repeat in Find text and Find page (key repeats never reach Lua).
local function rawHeld(raw)
    for id,name in pairs(buttons) do if name==raw and input.isControllerButtonPressed(id) then return true end end
    for code,name in pairs(keys) do if name==raw and input.isKeyPressed(code) then return true end end
    if state.move then
        for name,id in pairs(moveButtons) do if name==raw and input.isActionPressed(id) then return true end end
        for id,name in pairs(moveActionKeys) do if name==raw and input.isActionPressed(id) then return true end end
    end
    for key,axis in pairs(triggerAxes) do
        if triggerKey(key)==raw and input.getAxisValue(axis)>=0.3 then return true end
    end
    return false
end
local function pollRepeat(dt)
    local r=state.rep
    if not r then return end
    if not findMode(state.mode) or not rawHeld(r.raw) then state.rep=nil; return end
    r.t=r.t+dt
    if r.t>=0.45 then
        r.t=r.t-0.09
        r.n=r.n+1
        action(r.raw,true)
    end
end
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
    s.move=moveProfile()
    pollTriggers()
    if not state then return end
    pollActivate()
    if not state then return end
    pollMoveButtons()
    if not state then return end
    pollRepeat(dt)
    if not state then return end
    if s.poseDelay then s.poseDelay=math.max(0,s.poseDelay-dt) end
    if s.equipped and s.propId and s.attachmentFrames==nil then
        -- PS3 (v4.57): native weapon cycling (Navigation D-pad) swapped the folio for another item.
        local held=Actor.getEquipment(self)[right]
        if not held or string.lower(held.recordId)~=string.lower(s.propId) then s.equipped=false end
    end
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
    if s.turning and seated() then s.turning=false; draw() end
    cameraFrame(s,dt)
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
        onControllerButtonPress=function(id)
            if id==b.RightStick then
                if not state then return end
                if toggleTurning() then draw() end
                return false
            end
            return action(buttons[id])
        end,
        onKeyPress=keyPress,
        onInputAction=inputAction,
    },
}

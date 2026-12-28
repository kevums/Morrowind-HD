local core=require('openmw.core')
local camera=require('openmw.camera')
local I=require('openmw.interfaces')
local self=require('openmw.self')
local Actor=require('openmw.types').Actor
local input=require('openmw.input')
local ambient=require('openmw.ambient')
local storage=require('openmw.storage')
local vfs=require('openmw.vfs')
local epub=require('scripts.morrowread.epub')
local view=require('scripts.morrowread.view')
local section=storage.playerSection('MorrowRead')
local folder='morrowread/books/'
local right,left=Actor.EQUIPMENT_SLOT.CarriedRight,Actor.EQUIPMENT_SLOT.CarriedLeft
local state,restoreOnLoad
local closing=0
local limits={font=5,spread=2,view=3,light=5,hold=2}
local defaults={font=2,spread=1,view=1,light=4,hold=1}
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
    if state.leaf then state.leaf:destroy() end
    state.leaf,state.turn=nil,nil
end
local function restoreGear(old)
    if not old then return end
    local eq=Actor.getEquipment(self)
    for _,slot in ipairs({left,right}) do
        local item=old[slot]
        eq[slot]=item and item:isValid() and item or nil
    end
    Actor.setEquipment(self,eq)
    Actor.setStance(self,old.stance)
    if old.camera then camera.setMode(old.camera) end
    if old.hud~=nil then I.UI.setHudVisibility(old.hud) end
end
local function close()
    if not state then return end
    remember()
    closeFile()
    if state.element then state.element:destroy() end
    local old=state.old
    state=nil
    closing=0.30
    I.Controls.overrideUiControls(false)
    I.Controls.overrideCombatControls(false)
    I.Controls.overrideMovementControls(false)
    restoreGear(old)
    core.sendGlobalEvent('MorrowReadCleanup',self)
    ambient.playSound('book close')
end
local function equip()
    if state.poseDelay and state.poseDelay>0 then return end
    local id=state.o.hold==1 and 'morrowread_hold_one' or 'morrowread_hold_two'
    local item=Actor.inventory(self):find(id)
    if not item then return end
    local eq=Actor.getEquipment(self)
    local strap=state.o.hold==2 and Actor.inventory(self):find('morrowread_strap') or nil
    if state.o.hold==2 and not strap then return end
    eq[right],eq[left]=item,strap
    Actor.setEquipment(self,eq)
    Actor.setStance(self,Actor.STANCE.Weapon)
    state.equipped=true
end
local function setView()
    local mode=state.o.view==2 and camera.MODE.ThirdPerson or camera.MODE.FirstPerson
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
local labels={'Resume reading','Library','Set bookmark','Go to bookmark','Pages','View','Hold','Font','Brightness','Put away'}
local function options()
    local o=state.o
    local values={[5]=o.spread==2 and 'Two' or 'One',[6]=({'In hand','Over shoulder','Close'})[o.view],
        [7]=o.hold==2 and 'Two hands' or 'One hand',[8]=o.font..' / 5',[9]=o.light..' / 5'}
    local result={}
    for i,label in ipairs(labels) do result[i]=label..(values[i] and '  ·  '..values[i] or '') end
    return result
end
local function draw()
    local s=state
    if not s then return end
    local g=view.geometry(s.o)
    local model={g=g,options=s.o,mode=s.mode,title='MorrowRead',footer='Cross  Select     Circle  Back     Square / Triangle  Browse'}
    if s.mode=='read' then
        model.title=s.book.title~='' and s.book.title or s.path:sub(#folder+1)
        model.texts={s.pages[s.page].text}
        if s.o.spread==2 and s.pages[s.page+1] then model.texts[2]=s.pages[s.page+1].text end
        model.footer=string.format('%d/%d  ·  %d/%d     Left / Right  Turn     Cross  Options',
            s.chapter,#s.book.chapters,s.page,#s.pages)
    elseif s.mode=='loading' then
        model.body='Opening section…'; model.footer='Circle  Cancel'
    elseif s.mode=='error' then
        model.body=s.error; model.footer='Circle  Library'
    else
        local library=s.mode=='library'
        local items=library and s.files or options()
        model.title=library and 'MorrowRead  /  Library' or 'Reading options'
        local rows=math.max(1,math.floor((g.h-2*g.margin-3*g.small-12)/((g.small+1)*1.2)))
        local first=1+math.floor((s.index-1)/rows)*rows
        local lines={}
        for i=first,math.min(#items,first+rows-1) do
            local line=library and items[i]:sub(#folder+1,-6) or items[i]
            lines[#lines+1]=(i==s.index and '›  ' or '    ')..line
        end
        model.body=#items>0 and table.concat(lines,'\n') or 'Copy EPUB files to morrowread/content/morrowread/books, then restart the game.'
        if s.notice then model.footer=s.notice end
    end
    s.element=view.render(s.element,model)
end
local function openReader()
    if state then return end
    local eq=Actor.getEquipment(self)
    state={old={[left]=eq[left],[right]=eq[right],stance=Actor.getStance(self),
        camera=camera.getMode(),hud=I.UI.isHudVisible()},o=prefs(),settle=0.30}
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
local function job(fn)
    state.mode='loading'
    state.job=coroutine.create(function()
        local count=0
        local function tick()
            count=count+1
            if count>=3 then count=0; coroutine.yield() end
        end
        fn(tick)
    end)
    draw()
end
local function layout(offset,tick)
    local s=state
    local g=view.geometry(s.o)
    s.pages=epub.paginate(s.text,g.cols,g.rows,tick)
    local p=1
    while p<#s.pages and s.pages[p+1].offset<=offset do p=p+1 end
    s.page=1+math.floor((p-1)/s.o.spread)*s.o.spread
    s.mode='read'
    remember()
end
local function loadChapter(index,offset,tick)
    state.chapter=index
    state.pages=nil
    state.text=epub.chapter(state.book,index,tick)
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
    if p<1 or p>#s.pages then
        local index=s.chapter+dir
        if index<1 or index>#s.book.chapters then return end
        job(function(tick) loadChapter(index,dir<0 and math.huge or 1,tick) end)
    else
        local outgoing=dir==1 and math.min(#s.pages,s.page+s.o.spread-1) or s.page
        local incoming=dir==1 and p or math.min(#s.pages,p+s.o.spread-1)
        s.turn={time=0,dir=dir,page=p,front=s.pages[outgoing].text,back=s.pages[incoming].text}
    end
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
    elseif i==10 then close(); return
    else
        local key=({'spread','view','hold','font','light'})[i-4]
        local offset=state.pages[state.page].offset
        state.o[key]=1+(state.o[key]-1+dir)%limits[key]
        section:set('options',state.o)
        if key=='view' then setView() end
        if key=='hold' then equip() end
        if key~='light' then
            job(function(tick) layout(offset,tick); state.mode='options' end)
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
        elseif mode=='loading' or mode=='error' then list()
        else close(); return false end
    elseif mode=='read' then
        if key=='select' then state.mode='options'; state.index=1
        else pageTurn((key=='prev' or key=='up') and -1 or 1); return false end
    elseif mode=='options' or mode=='library' then
        if key=='select' then
            if mode=='options' then selectOption(1)
            elseif state.files[state.index] then openFile(state.files[state.index]) end
            return false
        elseif mode=='options' and (key=='prev' or key=='next') and state.index>=5 and state.index<=9 then
            selectOption(key=='prev' and -1 or 1); return false
        else
            local n=mode=='options' and #labels or #state.files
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
    closing=math.max(0,closing-dt)
    if restoreOnLoad then restoreGear(restoreOnLoad); restoreOnLoad=nil; core.sendGlobalEvent('MorrowReadCleanup',self) end
    local s=state
    if not s then return end
    s.settle=math.max(0,s.settle-dt)
    if Actor.isDead(self) or (s.settle==0 and I.UI.getMode()) then close(); return end
    if s.poseDelay then s.poseDelay=math.max(0,s.poseDelay-dt) end
    if not s.equipped then equip() end
    if s.job then
        local ok,err=coroutine.resume(s.job)
        if not ok then
            closeFile()
            s.error='Unable to read this EPUB.\n'..tostring(err):gsub('^.-:%d+: ','')
            s.mode='error'; draw()
        elseif coroutine.status(s.job)=='dead' then s.job=nil; draw() end
    elseif s.turn then
        local t=s.turn
        t.time=math.min(1,t.time+dt/0.25)
        if t.time>=0.5 and s.page~=t.page then s.page=t.page; remember(); draw() end
        if t.time==1 then
            if s.leaf then s.leaf:destroy() end
            s.turn,s.leaf=nil,nil
        else
            s.leaf=view.turn(s.leaf,view.geometry(s.o),t.time,t.dir,s.o.spread,
                t.time<0.5 and t.front or t.back,s.o.light)
        end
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
            core.sendGlobalEvent('MorrowReadReady',self)
        end,
        onSave=function() return state and {held=state.old} or {} end,
        onFrame=frame,
        onControllerButtonPress=function(id) return action(buttons[id]) end,
        onKeyPress=function(event) return action(keys[event.code]) end,
    },
}

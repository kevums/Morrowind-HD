-- Emulator test copies only, never in a package. Opens, scrolls and closes the inventory window by the steps of p536packplan.lua.
local core=require('openmw.core')
local self=require('openmw.self')
local types=require('openmw.types')
local v2=require('openmw.util').vector2
local I=require('openmw.interfaces')
local plan=require('scripts.inventoryextenderredone.p536packplan')
local clock=core.getRealTime
local index,step,since,frames=0,nil,0,0
local last,finished,filled
local raw={}
local function say(text) print('[P536] '..text) end
local function report(label)
    local sum,long,top=0,0,0
    local sorted={}
    for i,v in ipairs(raw) do sum=sum+v;sorted[i]=v;if v>50 then long=long+1 end;top=math.max(top,v) end
    table.sort(sorted)
    local n=#raw
    local kib=core.ps3BoatStep and core.ps3BoatStep(0,0) or 0
    say(string.format('FRAMES label=%s fps=%.2f over50=%d lua_kib=%d n=%d mean=%.2f p50=%.2f p95=%.2f max=%.2f',label,n>0 and 1000*n/sum or 0,long,kib,
        n,n>0 and sum/n or 0,sorted[math.ceil(n*.5)] or 0,sorted[math.ceil(n*.95)] or 0,top))
    if step.raw then
        local text='';for i=1,math.min(n,step.raw) do text=text..' '..string.format('%d',math.floor(raw[i]+.5)) end
        say('RAW label='..label..text)
    end
    raw={}
end
local function grid()
    local api=I.InventoryExtenderRedone
    local handler=api and api.getWindow('Inventory')
    return handler and handler.table
end
local function fail(text) say('FAIL step='..tostring(index)..' '..(step and step.op or '?')..' '..text);finished=true end
local ops={}
ops['goto']={start=function() core.sendGlobalEvent('P536_PackGoto',step) end,done=function()
    local p=self.position
    return math.abs(p.x-step.x)<120 and math.abs(p.y-step.y)<120 and types.Actor.isOnGround(self)
end,limit=60}
ops.wait={done=function() return since>=step.s end}
ops.clear={start=function() raw={} end,done=function() return frames>=2 end}
ops.report={start=function() report(step.label) end,done=function() return frames>=3 end}
ops.pack={start=function() filled=false;core.sendGlobalEvent('P536_PackFill',{scale=step.scale}) end,done=function() return filled and since>=2 end,limit=60}
ops.mark={start=function() say('MARK '..step.name);if core.ps3Mark then core.ps3Mark(step.name) end end,done=function() return frames>=2 end}
ops.open={start=function() raw={};I.UI.addMode('Interface') end,done=function()
    if step.stock then return I.UI.getMode()=='Interface' and since>=(step.s or 1) end
    local t=grid()
    return I.UI.getMode()=='Interface' and I.UI.isWindowVisible('Inventory') and t and t.filteredItems and since>=(step.s or 1)
end,limit=30}
ops.view={start=function() local t=grid();if t and t.showGrid~=step.grid then t:setShowGrid(step.grid) end end,done=function() return frames>=6 end}
ops.scroll={start=function() local t=grid();if t then t:setPosition(0) end end,done=function()
    local t=grid();if not t then return true end
    local list=t:currentScrollable()
    local far=list:_getMaxScroll()
    local at=frames/step.frames
    t:setPosition(far*(at<=1 and at or math.max(0,2-at)))
    if frames==step.frames then
        local a,b=list:getVisibleItemRange()
        say(string.format('BOTTOM items=%d visible=%d-%d max=%.0f grid=%s',#t.filteredItems,a,b,far,tostring(t.showGrid)))
    end
    return at>=2
end,limit=120}
ops.glide={start=function() local t=grid();if t then t:setPosition(0) end end,done=function()
    local t=grid();if not t then return true end
    local list=t:currentScrollable()
    local height=list.state.itemHeight or list.state.itemSize and list.state.itemSize.y or list.state.cellHeight or 24
    if frames%step.every==0 then t:setPosition(math.min(list:_getMaxScroll(),frames/step.every*height)) end
    if frames==step.frames then
        local a,b=list:getVisibleItemRange()
        say(string.format('GLIDE height=%s visible=%d-%d grid=%s',tostring(height),a,b,tostring(t.showGrid)))
    end
    return frames>=step.frames
end,limit=120}
-- L1/R1 through the categories; and what an equip, a use or a drop makes the window do.
local function window() local api=I.InventoryExtenderRedone;return api and api.getWindow('Inventory') end
ops.cats={done=function()
    if frames%step.every==0 then window().categoryFilter:cycleCategory(1) end
    return frames>=step.frames
end,limit=120}
ops.renew={done=function()
    if frames%step.every==0 then window():update() end
    return frames>=step.frames
end,limit=120}
-- The selection as the D-pad moves it, with its tooltip; `tip` leaves it on one item.
ops.tip={start=function() local t=grid();if t then t:setHovered(step.index or 5,true) end end,done=function() return since>=step.s end}
ops.untip={start=function() local t=grid();if t then t:setHovered(nil) end end,done=function() return frames>=2 end}
ops.walk={start=function() local t=grid();if t then t:setPosition(0);t:setHovered(1,true) end end,done=function()
    local t=grid();if not t then return true end
    if frames%step.every==0 then t:shiftHoveredItem(t.showGrid and v2(1,0) or v2(0,1)) end
    if frames==step.frames then
        local row,at=t:getHovered()
        say(string.format('WALK at=%s item=%s grid=%s',tostring(at),tostring(row and row.Name),tostring(t.showGrid)))
    end
    return frames>=step.frames
end,limit=120}
ops.place={start=function() local t=grid();if t then t:setPosition(step.part*t:currentScrollable():_getMaxScroll()) end end,done=function() return frames>=4 end}
ops.shot={start=function() end,done=function()
    if since>=1 and not step.said then step.said=true;say('SHOT '..step.name) end
    return since>=(step.s or 6)
end,limit=60}
-- padfeed.py plays the line on a virtual gamepad (go.py --pad).
local padNo=0
ops.pad={start=function() padNo=padNo+1;step.ends=clock()+step.s;say(string.format('PAD %d %s',padNo,step.seq)) end,done=function() return clock()>=step.ends end}
-- What the windows hold, as text: the same steps must give the same lines with 5.35 and 5.36.
local function value(v) if type(v)=='function' then return v() end;return v end
local function dump()
    local api=I.InventoryExtenderRedone;local windows=0
    api.forEachOpenWindow(function(h)
        local list=h.table and h.table.filteredItems or {}
        local hash,first=5381,{}
        for i,row in ipairs(list) do
            local text=tostring(value(row.Name))..'*'..tostring(row.getCount())..(value(row.isActive) and '!' or '')..(value(row.isFavorite) and '+' or '')..(value(row.isDisabled) and '-' or '')
            for k=1,#text do hash=(hash*33+text:byte(k))%4294967296 end
            if i<=5 then first[i]=text end
        end
        local row,at;if h.table then row,at=h.table:getHovered() end
        windows=windows+1
        say(string.format('DUMP %s %s mode=%s rows=%d hash=%08x at=%s item=%s grid=%s first=%s',step.label,tostring(h.role),tostring(h.mode),#list,hash,tostring(at),
            tostring(row and value(row.Name)),tostring(h.table and h.table.showGrid),table.concat(first,'|')))
    end)
    local worn={};for slot,item in pairs(types.Actor.getEquipment(self)) do worn[#worn+1]=slot..'='..item.recordId end;table.sort(worn)
    local held=api.getDraggingObject()
    local bag=types.Actor.inventory(self);local pieces=0;for _,item in ipairs(bag:getAll()) do pieces=pieces+item.count end
    local at=I.UIToolkit and I.UIToolkit.getCursorPos()
    local tip=I.UTKTooltips and I.UTKTooltips.currentTooltip()
    say(string.format('DUMP %s player windows=%d ui=%s pieces=%d gold=%d load=%.2f held=%s pointer=%s tip=%s worn=%s',step.label,windows,tostring(I.UI.getMode()),pieces,bag:countOf('gold_001'),
        types.Actor.getEncumbrance(self),tostring(held and (held.recordId or held.item and held.item.recordId)),
        (at and string.format('%d,%d',at.x,at.y) or '-')..(I.GamepadControls.isGamepadCursorActive() and '' or '(off)')..(I.UIToolkit.Popups.hasActivePopup() and '(prompt)' or '')..(I.UIToolkit.getCtx().ps3Hold and '(hold)' or ''),tostring(tip~=nil),table.concat(worn,' ')))
end
ops.dump={start=dump,done=function() return frames>=2 end}
-- A chest or a merchant with fixed goods, and the engine's own window for it.
local target
ops.make={start=function() target=nil;core.sendGlobalEvent('P536_PackMake',step) end,done=function() return target~=nil and since>=2 end,limit=30}
ops.look={start=function() core.sendGlobalEvent('P536_PackLook',{object=target,label=step.label}) end,done=function() return frames>=4 end}
-- The person of the last 'make' follows, loses the strength to a greater bonewalker's curse, and where they are with what strength and load.
ops.follow={start=function() core.sendGlobalEvent('P536_PackFollow',{object=target}) end,done=function() return since>=(step.s or 2) end}
ops.curse={start=function() core.sendGlobalEvent('P536_PackCurse',{object=not step.me and target or nil,times=step.times}) end,done=function() return since>=(step.s or 2) end}
ops.drink={start=function() core.sendGlobalEvent('P536_PackDrink',{object=target,item=step.item}) end,done=function() return since>=(step.s or 2) end}
ops.gap={start=function() core.sendGlobalEvent('P536_PackGap',{object=target,label=step.label}) end,done=function() return frames>=4 end}
local focus
local function watchFocus()
    local kit=focus and I.UIToolkit
    local now=kit and kit.WindowManager.getFocusedWindowId()
    if now and now~=focus.last then focus.last=now;focus.all=focus.all..'>'..now end
end
ops.with={start=function() focus={all=''};I.UI.setMode(step.mode,{target=target}) end,done=function()
    if I.UI.getMode()~=step.mode or since<(step.s or 2) then return false end
    say('FOCUS '..step.mode..' '..focus.all);focus=nil
    return true
end,limit=30}
-- Any window of the game itself by its mode; not every one opens for every target, the line says which mode is on then.
ops.mode={start=function()
    local item=step.item and types.Actor.inventory(self):find(step.item)
    if step.item and not item then say('MODE no '..step.item) end
    I.UI.setMode(step.mode,item and {target=item} or step.target and {target=target} or nil)
end,done=function()
    if since<(step.s or 2) then return false end
    say('MODE '..step.mode..' now='..tostring(I.UI.getMode()));return true
end,limit=30}
-- A window stays open until the pad has closed it, or for s seconds.
ops.hold={start=function() say('HOLD '..step.name..' open '..tostring(I.UI.getMode())) end,done=function()
    if since<0.7 then return false end
    if not I.UI.getMode() then say(string.format('HOLD %s closed after %.1f s',step.name,since));return true end
    if since<step.s then return false end
    say('HOLD '..step.name..' still open '..tostring(I.UI.getMode()));return true
end,limit=600}
-- A scroll or a book lies on the ground and the player activates it: the game's own window with "Take". taken: what is on the screen and where it is.
ops.lay={start=function() core.sendGlobalEvent('P536_PackLay',{item=step.item,owner=step.owner}) end,done=function() return I.UI.getMode()~=nil and since>=(step.s or 2) end,limit=30}
ops.taken={start=function() core.sendGlobalEvent('P536_PackTaken',{label=step.label,ui=tostring(I.UI.getMode())}) end,done=function() return since>=(step.s or 0.5) end}
ops.close={start=function() raw={};if I.UI.getMode() then I.UI.removeMode(I.UI.getMode()) end end,done=function() return not I.UI.getMode() and since>=(step.s or 1) end,limit=30}
-- The buttons stored in the settings of the inventory mod; set={c_Activate='Y',...} stores others, as the settings page does.
ops.binds={start=function()
    local D=require('scripts.InventoryExtenderRedone.config.defaults')
    local kinds=require('scripts.UIToolkit.config.defaults').Device
    local buttons=require('openmw.input').CONTROLLER_BUTTON
    local section=require('openmw.storage').playerSection(D.Section.Keybinds)
    local names={};for name,code in pairs(buttons) do names[code]=name end
    for key,value in pairs(step.set or {}) do
        if type(value)=='string' then
            local list={}
            for _,bind in ipairs(section:getCopy(key)) do list[#list+1]={device=bind.device,code=bind.device==kinds.Controller and buttons[value] or bind.code} end
            value=list
        end
        section:set(key,value)
    end
    local text={}
    for _,key in ipairs({'c_Activate','c_TransferAll','c_Favorite'}) do
        local found='none'
        for _,bind in ipairs(section:get(key) or {}) do if bind.device==kinds.Controller then found=names[bind.code] end end
        text[#text+1]=key..'='..tostring(found)
    end
    say('BINDS '..tostring(step.label)..' '..table.concat(text,' ')..' layout='..tostring(section:get('b_Ps3Layout')))
end,done=function() return since>=(step.s or 1) end}
-- The emulator's fake wand cannot turn, its pointer stays in the middle of the picture. So the window comes to the pointer: row N of the
-- window named (or the point x,y in it, from its upper left corner), and the other windows leave the middle.
ops.under={start=function()
    local at=I.UIToolkit.getCursorPos();local found
    I.InventoryExtenderRedone.forEachOpenWindow(function(h,w)
        if tostring(h.role)~=step.window then w:setPosition(v2(at.x+500,60)) else
            found=true
            local x,y=step.x or 170,step.y or 136+18*((step.row or 1)-1)
            w:setPosition(v2(at.x-x,at.y-y))
            I.UIToolkit.WindowManager.focusWindow(w.id)   -- as a pointer does that moves onto a window
        end
    end)
    if not found then fail('no window '..tostring(step.window)) end
end,done=function() return frames>=8 end}
local function advance()
    index=index+1;step=plan.steps[index];since,frames=0,0
    if not step then finished=true;say('DONE steps='..#plan.steps);return end
    if not ops[step.op] then fail('unknown step');return end
    say(string.format('STEP %d %s %s',index,step.op,step.label or step.name or ''))
    if ops[step.op].start then ops[step.op].start() end
end
local function onFrame()
    local now=clock()
    local passed=last and now-last or 0
    if last then raw[#raw+1]=passed*1000 end
    last=now
    if finished or not self.cell then return end
    frames=frames+1
    watchFocus()
    if index==0 then
        if frames>=30 then raw={};advance() end
        return
    end
    since=since+math.min(passed,1)
    local ok,done=pcall(ops[step.op].done)
    if not ok then fail(tostring(done)) elseif done then advance()
    elseif since>(ops[step.op].limit or 1e9) then fail('timeout') end
end
return {engineHandlers={onFrame=onFrame},eventHandlers={P536_PackFilled=function() filled=true end,P536_PackMade=function(data) target=data.object end}}

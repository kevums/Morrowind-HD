-- Emulator test copies only, never in a package. Runs the steps of p536plan.lua once and reports.
local core=require('openmw.core')
local self=require('openmw.self')
local nearby=require('openmw.nearby')
local types=require('openmw.types')
local camera=require('openmw.camera')
local I=require('openmw.interfaces')
local lib=require('scripts.Watercraft.p536')
local plan=require('scripts.Watercraft.p536plan')
local clock=core.getRealTime
local index,step,since,frames=0,nil,0,0
local reloaded
local last,lastSim
local samples,raw={},{}
local boat,epoch,seated,wanted
local finished=false
local spoken
local function say(text) print('[P536] '..text) end
local function drive(throttle,steer) self:sendEvent('P536_Drive',{throttle=throttle,steer=steer}) end
local function clear()
    samples,raw={},{}
    self:sendEvent('P536_Clear',{});core.sendGlobalEvent('P536_ClearGlobal',{})
end
local function report(label)
    local long=0;for _,v in ipairs(samples) do if v>50 then long=long+1 end end
    local sum=0;for _,v in ipairs(samples) do sum=sum+v end
    local kib=core.ps3BoatStep and core.ps3BoatStep(0,0) or 0
    say(string.format('FRAMES label=%s fps=%.2f over50=%d lua_kib=%d %s',label,#samples>0 and 1000*#samples/sum or 0,long,kib,lib.spread(samples)))
    if step.raw then
        local text='';for i=1,math.min(#raw,70) do text=text..' '..string.format('%d',math.floor(raw[i]+.5)) end
        say('RAW label='..label..text)
    end
    self:sendEvent('P536_Report',{label=label});core.sendGlobalEvent('P536_ReportGlobal',{label=label})
    samples,raw={},{}
end
local function fail(text) say('FAIL step='..tostring(index)..' '..(step and step.op or '?')..' '..text);finished=true;drive(0,0) end
local function find()
    for _,object in ipairs(nearby.activators) do
        if object:isValid() and object.enabled and object.recordId:lower()==(wanted or plan.boat or 'wc_boat_dunmer_gondola') then return object end
    end
end
local function tap(intent)
    core.sendGlobalEvent('WC_BoatAction',{boat=boat,action='tap',intent=intent,at=core.getRealTime(),
        viewYaw=camera.getYaw(),viewPitch=camera.getPitch()})
end
local ops={}
-- air: the place is high above the ground, for a flight (ops.fly).
local function float(power) types.Actor.activeEffects(self):set(power,'levitate') end
ops['goto']={start=function() if step.air then float(200) end;core.sendGlobalEvent('P536_Goto',step) end,done=function()
    local p=self.position
    if step.air then return math.abs(p.x-step.x)<=400 and math.abs(p.y-step.y)<=400 and since>=1 end
    if math.abs(p.x-step.x)>120 or math.abs(p.y-step.y)>120 or not (types.Actor.isOnGround(self) or types.Actor.isSwimming(self)) then return false end
    boat=find()
    return boat~=nil or step.alone==true
end,limit=40}
-- Onto the boat, wherever it has gone to.
ops.toboat={start=function()
    boat=find()
    if boat then local p=boat.position;core.sendGlobalEvent('P536_Goto',{x=p.x,y=p.y,z=p.z+90,yaw=0}) else say('TOBOAT no boat near') end
end,done=function() return since>=4 end}
ops.wait={done=function() return since>=step.s end}
-- Straight ahead through the air for s seconds, a picture every `every` seconds.
ops.fly={start=function() float(step.power or 200);step.n=0;I.Controls.overrideMovementControls(true) end,done=function()
    local go=since<step.s
    self.controls.movement=go and 1 or 0;self.controls.run=go;self.controls.sideMovement=0
    if go and step.every and since>=step.n*step.every then
        step.n=step.n+1
        local p=self.position
        say(string.format('AT %s%02d %.0f,%.0f,%.0f sim=%.2f',step.name,step.n,p.x,p.y,p.z,core.getSimulationTime()))
        say(string.format('SHOT %s%02d',step.name,step.n))
    end
    if go then return false end
    float(0);I.Controls.overrideMovementControls(false)
    return true
end}
-- On foot straight ahead for s seconds.
ops.walk={start=function() I.Controls.overrideMovementControls(true) end,done=function()
    local go=since<step.s
    self.controls.movement=go and 1 or 0;self.controls.run=false;self.controls.sideMovement=0
    if go then return false end
    I.Controls.overrideMovementControls(false)
    return true
end}
-- Among the people and creatures of a parade are enemies: nobody acts, and the player cannot be hurt.
local function truce()
    local debug=require('openmw.debug')
    if not debug.isGodMode() then debug.toggleGodMode() end
    if debug.isAIEnabled() then debug.toggleAI() end
end
ops.parade={start=function() truce();core.sendGlobalEvent('P536_Parade',step) end,done=function() return since>=(step.s or 3) end}
-- For a long run: the player cannot be hurt, everybody else goes on acting.
ops.safe={start=function() local debug=require('openmw.debug');if not debug.isGodMode() then debug.toggleGodMode() end end,done=function() return frames>=2 end}
ops.crowd={start=function() core.sendGlobalEvent('P536_Crowd',step) end,done=function() return since>=(step.s or 4) end}
ops.hour={start=function() core.sendGlobalEvent('P536_Hour',step) end,done=function() return since>=(step.s or 1) end}
ops.release_people={start=function() core.sendGlobalEvent('P536_Release',step) end,done=function() return since>=(step.s or 1) end}
-- The PS3's clock (use-ps3-clock-for-game-time): wait until the sky shows this hour.
ops.sky={start=function() say(string.format('SKY %.3f, waiting for %.3f',core.ps3SkyHour() or -1,step.past)) end,done=function()
    local h=core.ps3SkyHour()
    return not h or (h-step.past)%24<12
end,limit=300}
ops.folk={start=function() core.sendGlobalEvent('P536_Folk',step) end,done=function() return since>=(step.s or 1) end}
ops.lamps={start=function() core.sendGlobalEvent('P536_Lamps',step) end,done=function() return since>=(step.s or 1) end}
ops.chests={start=function() core.sendGlobalEvent('P536_Chests',step) end,done=function() return since>=(step.s or 1) end}
ops.fill={start=function() core.sendGlobalEvent('P536_Fill',step) end,done=function() return since>=(step.s or 1.5) end}
ops.reset={start=function() core.sendGlobalEvent('WC_ResetBoats') end,done=function() return since>=(step.s or 2) end}
ops.torches={start=function() core.sendGlobalEvent('P536_Torches',step) end,done=function() return since>=(step.s or 1) end}
-- Turn on the spot, a whole circle in s seconds.
ops.turn={start=function() step.yaw0=camera.getYaw();step.was=0 end,done=function()
    local want=math.min(1,since/step.s)*2*math.pi
    self.controls.yawChange=want-step.was;step.was=want
    if since<step.s then return false end
    self.controls.yawChange=0
    return true
end}
-- A window of the game for some seconds of real time (the plan's own clock stands still while it is open).
local opened
ops.talk={start=function()
    local best,least=nil,1e9
    for _,one in ipairs(nearby.actors) do
        local d=(one.position-self.position):length()
        if one~=self.object and types.NPC.objectIsInstance(one) and not types.Actor.isDead(one) and d<least then best,least=one,d end
    end
    say('TALK '..(best and best.recordId or 'nobody')..' '..(step.mode or 'Dialogue'))
    opened=clock()+step.s
    I.UI.setMode(step.mode or 'Dialogue',(step.mode or 'Dialogue')=='Dialogue' and {target=best} or nil)
end,done=function() return opened==nil end}
-- Another boat in the place of the last one; travel: no boat has to be there.
ops.summon={start=function() wanted=require('scripts.Watercraft.models').get(step.id).activatorId:lower();core.sendGlobalEvent('P536_Summon',{id=step.id,old=boat,x=step.x,y=step.y,yaw=step.yaw or 0,deck=step.deck});boat=nil end,
    done=function() boat=find();return boat~=nil and since>=2 end,limit=20}
ops.guard={start=function() core.sendGlobalEvent('P536_Guard',{x=step.x,y=step.y,z=step.z}) end,done=function() return since>=(step.s or 2) end}
ops.act={start=function() core.sendGlobalEvent('WC_BoatAction',{boat=boat,action=step.action,storageId=step.storageId,lightId=step.lightId,mode=step.mode}) end,
    done=function() return since>=(step.s or 1.5) end}
-- The parts of crew-player.lua's test "is the player ashore", one by one.
local lists,decks,fleet=0,0,{}
local function footing(label)
    local util=require('openmw.util')
    local mask=nearby.COLLISION_TYPE.World+nearby.COLLISION_TYPE.HeightMap+nearby.COLLISION_TYPE.Door
    local p=self.position
    local hit=nearby.castRay(p+util.vector3(0,0,16),p-util.vector3(0,0,40),{collisionType=mask})
    say(string.format('FOOT %s at=%.1f,%.1f,%.1f ground=%s swims=%s exterior=%s level=%s hit=%s z=%s normal=%s on=%s same=%s crewlists=%d decks=%d',label,p.x,p.y,p.z,
        tostring(types.Actor.isOnGround(self)),tostring(types.Actor.isSwimming(self)),tostring(self.cell and self.cell.isExterior),tostring(self.cell and self.cell.waterLevel),
        tostring(hit.hit),hit.hitPos and string.format('%.1f',hit.hitPos.z) or '-',hit.hitNormal and string.format('%.2f,%.2f,%.2f',hit.hitNormal.x,hit.hitNormal.y,hit.hitNormal.z) or '-',
        hit.hitObject and hit.hitObject.recordId or '-',tostring(hit.hitObject~=nil and hit.hitObject==boat),lists,decks))
    for _,item in ipairs(fleet) do if item.boat:isValid() then
        local yaw=require('scripts.Watercraft.heel').yaw(item.boat);local b=item.boat.position;local d=item.deck
        local dx,dy=p.x-b.x,p.y-b.y;local x=math.cos(yaw)*dx-math.sin(yaw)*dy;local y=math.sin(yaw)*dx+math.cos(yaw)*dy
        if math.abs(dx)<2000 and math.abs(dy)<2000 then
            say(string.format('FOOT-BOAT %s %s at=%.0f,%.0f,%.0f yaw=%.3f player-in-boat=%.0f,%.0f,%.0f deck=%.0f..%.0f,%.0f..%.0f',label,item.boat.recordId,b.x,b.y,b.z,yaw,x,y,p.z-b.z,d.minX,d.maxX,d.minY,d.maxY))
        end
    end end
end
ops.who={start=function() footing(step.label);core.sendGlobalEvent('P536_Who',{boat=boat,label=step.label}) end,done=function() return since>=0.5 end}
ops.fittings={start=function() core.sendGlobalEvent('P536_Fittings',{boat=boat,label=step.label}) end,done=function() return since>=0.5 end}
ops.deep={start=function() core.sendGlobalEvent('P536_Deep',{yaw=step.yaw or 0}) end,done=function() return seated and since>=2 end,limit=20}
ops.clear={start=clear,done=function() return frames>=2 end}
ops.report={start=function() report(step.label) end,done=function() return frames>=3 end}
ops.mark={start=function()
    say('MARK '..step.name)
    if core.ps3Mark then core.ps3Mark(step.name) end
end,done=function() return frames>=2 end}
ops.board={start=function() seated=false;tap('board') end,done=function() return seated end,limit=15}
ops.release={start=function() tap('release') end,done=function() return not seated end,limit=15}
ops.view={start=function() self:sendEvent('P536_View',{}) end,done=function() return frames>=2 end}
ops.drive={start=function() drive(step.throttle or 0,step.steer or 0) end,done=function()
    if since<step.s then return false end
    if not step.keep then drive(0,0) end
    return true
end}
ops.pose={start=function()
    seated=false;drive(0,0)
    core.sendGlobalEvent('P536_Place',{x=step.x,y=step.y,yaw=step.yaw or 0})
end,done=function() return seated end,limit=30}
-- padfeed.py plays the line on a virtual gamepad (go.py --pad). While it runs, the view and the hull are watched.
local MODES={};for name,id in pairs(camera.MODE) do MODES[id]=name end
local function hull() return boat and boat:isValid() and boat.rotation:getYaw() or 0 end
local function turn(a,b) return (a-b+math.pi)%(2*math.pi)-math.pi end
local padNo,seen=0,nil
local function watch()
    local mode,view,pitch,at=MODES[camera.getMode()] or '?',camera.getYaw(),camera.getPitch(),boat and boat:isValid() and boat.position or self.position
    local h=hull()
    if not seen then seen={modes=mode,mode=mode,view=view,hull=h,rel=turn(view,h),ui='nil',uis='nil',left=0,right=0,sum=0,low=pitch,high=pitch,from=pitch,turned=0,x=at.x,y=at.y,step=0} end
    if mode~=seen.mode then seen.mode=mode;seen.modes=seen.modes..'>'..mode end
    local rel=turn(view,h);local d=turn(rel,seen.rel)
    seen.sum=seen.sum+d;seen.rel=rel;seen.left=math.min(seen.left,seen.sum);seen.right=math.max(seen.right,seen.sum);seen.step=math.max(seen.step,math.abs(d))
    seen.turned=seen.turned+turn(h,seen.hull);seen.hull=h
    seen.low,seen.high,seen.pitch=math.min(seen.low,pitch),math.max(seen.high,pitch),pitch
    seen.moved=math.sqrt((at.x-seen.x)^2+(at.y-seen.y)^2)
end
-- Keys for the boat's menu and pictures while it has stopped the world: {at=seconds, key='1'} or {at=, name=picture}.
local timed
local function watchTimed()
    if not timed then return end
    for _,item in ipairs(timed.list) do
        if not item.said and clock()>=timed.began+item.at then
            item.said=true
            if item.key and not I.UI.getMode() then say('KEY '..item.key..' not needed, the menu is closed')
            elseif item.key then self:sendEvent('P536_Key',{symbol=item.key});say('KEY '..item.key) else say('SHOT '..item.name) end
        end
    end
end
ops.menu={start=function() timed={began=clock(),list=step.list};core.sendGlobalEvent('WC_BoatAction',{boat=boat,action='menu'}) end,done=function()
    if clock()<timed.began+step.s then return false end
    timed=nil
    return true
end}
-- also while a window has stopped the plan's own clock
local function watchWindows()
    local now=tostring(I.UI.getMode())
    if seen and now~=seen.ui then seen.ui=now;seen.uis=seen.uis..'>'..now end
end
local function seenText()
    local far=boat and boat:isValid() and (camera.getPosition()-boat.position):length() or 0
    return string.format('modes=%s yaw_left=%.2f yaw_right=%.2f yaw_end=%.2f rel=%.3f pitch=%.2f..%.2f end=%.2f hull=%.3f moved=%.0f away=%.0f windows=%s',
        seen.modes,seen.left,seen.right,seen.sum,seen.rel,seen.low,seen.high,seen.pitch,seen.turned,seen.moved,far,seen.uis)
end
ops.pad={start=function()
    self:sendEvent('P536_Drive',{}) -- a placed boat may still hold my own throttle
    padNo=padNo+1;step.began=clock();step.ends=step.began+step.s;seen=nil;watch()
    say(string.format('PAD %d %s',padNo,step.seq))
end,done=function()
    watch()
    for _,shot in ipairs(step.shots or {}) do
        if not shot.said and clock()>=step.began+shot.at then shot.said=true;say('SHOT '..shot.name) end
    end
    if clock()<step.ends then return false end
    say(string.format('SEEN %s %s',step.label or step.seq,seenText()))
    return true
end}
-- A pad step that opens a window: it stops the plan's clock, so the pictures go by the timed list.
ops.window={start=function()
    self:sendEvent('P536_Drive',{})
    padNo=padNo+1;timed={began=clock(),list=step.list};step.ends=timed.began+step.s;seen=nil;watch()
    say(string.format('PAD %d %s',padNo,step.seq))
end,done=function()
    if clock()<step.ends then return false end
    timed=nil
    return true
end}
ops.state={start=function() seen=nil;watch();say('STATE '..step.label..' '..seenText()..' seated='..tostring(seated)) end,done=function() return frames>=2 end}
-- Save and load through the menu script; the save itself holds the step to go on with.
local resume
ops.save={start=function() resume=index+2;types.Player.sendMenuEvent(self,'P536_Save',{}) end,done=function() return since>=(step.s or 6) end}
ops.load={start=function() types.Player.sendMenuEvent(self,'P536_Load',{}) end,done=function() return false end,limit=60}
ops.forget={start=function() types.Player.sendMenuEvent(self,'P536_Forget',{}) end,done=function() return since>=2 end}
-- shots.py takes a picture when it reads this line.
ops.shot={start=function() say('SHOT '..step.name) end,done=function() return since>=(step.s or 4) end}
local function advance()
    index=index+1;step=plan.steps[index];since,frames=0,0
    if not step then
        finished=true;drive(0,0);say('DONE steps='..#plan.steps);return
    end
    if not ops[step.op] then fail('unknown step');return end
    local p=boat and boat:isValid() and boat.position or self.position
    say(string.format('STEP %d %s %s at=%.1f,%.1f,%.1f sim=%.3f',index,step.op,step.label or step.name or '',p.x,p.y,p.z,core.getSimulationTime()))
    if ops[step.op].start then ops[step.op].start() end
end
local function onFrame(dt)
    local now=clock()
    if last then samples[#samples+1]=(now-last)*1000;raw[#raw+1]=samples[#samples] end
    last=now
    watchWindows()
    watchTimed()
    if opened and clock()>=opened then opened=nil;I.UI.setMode() end
    if step and step.op=='window' and step.close and not step.closed and clock()>=step.ends and I.UI.getMode() then
        step.closed=true;say('CLOSED '..tostring(I.UI.getMode()));I.UI.setMode()
    end
    -- Somebody of the line-up starts a conversation by force: close it, the plan's clock stands still meanwhile.
    if step and step.op=='parade' and I.UI.getMode() then
        spoken=spoken or now
        if now-spoken>1.5 then say('CLOSED '..tostring(I.UI.getMode()));spoken=nil;I.UI.setMode() end
    else spoken=nil end
    if finished or dt<=0 or core.isWorldPaused() or I.UI.getMode() or not self.cell then return end
    local sim=core.getSimulationTime()
    if sim==lastSim then return end
    local passed=lastSim and sim-lastSim or 0;lastSim=sim
    if index==0 then
        frames=frames+1
        if frames>=8 then clear();advance() end
        return
    end
    since=since+passed;frames=frames+1
    if reloaded and frames>=20 then reloaded=nil;boat=boat or find();advance();return end
    if reloaded then return end
    if types.Actor.isDead(self) then fail('player died');return end
    if ops[step.op].done() then advance()
    elseif since>(ops[step.op].limit or 1e9) then fail('timeout') end
end
return {
    engineHandlers={onFrame=onFrame,
        onSave=function() return {resume=resume,seated=seated,plan=plan.id} end,
        onLoad=function(data)
            if not (data and data.resume) then return end
            -- A save some other run made (go.py --save): on at the plan's own place.
            local at=plan.foreign and data.plan~=plan.id and plan.foreign or data.resume
            index=at-1;step=plan.steps[index];since,frames=0,0;last=nil;reloaded=true
            say(string.format('LOADED at step %d, seated in the save: %s',index,tostring(data.seated)))
        end},
    eventHandlers={
        WTP_Board=function(data) boat,epoch,seated=data.boat,data.epoch,true;say('BOARDED epoch='..tostring(epoch)) end,
        WTP_Coast=function(data) epoch,seated=data.epoch,false;say('RELEASED epoch='..tostring(epoch)) end,
        WTC_CrewList=function(data) lists=lists+1;fleet=data.boats or {} end,
        WTC_DeckStatus=function(data) decks=decks+1;say('DECK active='..tostring(data.active)..' boats='..#(data.boats or {})) end,
    },
}

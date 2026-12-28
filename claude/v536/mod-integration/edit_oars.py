"""oar-motion.lua, oar-ripples.lua and player.lua of 5.35 -> 5.36: the engine works out where the oar blades meet
the water (core.ps3OarRig, core.ps3OarMotion). Without those calls the scripts do it as before. Every edit names its
text once."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from edits import Edit

e = Edit('watercraft/content/scripts/Watercraft/oar-motion.lua')
e.once('''function M.new()
    local self={}
''', '''-- 5.36: the engine samples the tracks and places the blades with the same sums.
-- It keeps one copy of the keys for all scripts, so these need no raw tracks.
local function coreCall(name)
    local ok,call=pcall(function() return require('openmw.core')[name] end)
    return ok and type(call)=='function' and call or nil
end
local makeRig,makeMotion=coreCall('ps3OarRig'),coreCall('ps3OarMotion')
if not (makeRig and makeMotion) then makeRig,makeMotion=nil,nil end
local rigs={}
-- A race never changes, and its weight and height build a new table at every look: read them once.
local races={}
function M.race(id)
    local r=races[id]
    if not r then
        local race=require('openmw.types').NPC.races.records[id]
        local weight,height=race.weight,race.height
        r={isBeast=race.isBeast,weight={male=weight.male,female=weight.female},height={male=height.male,female=height.female}}
        races[id]=r
    end
    return r
end
-- Number of the engine's rig for these tracks, or false: use the functions above.
local function rigOf(variant,style)
    local profile=profiles.get(style)
    variant=ps3Variant(variant or 'xbase_anim',profile.file)
    local key=profile.id..'/'..variant
    local id=rigs[key]
    if id==nil then
        id=makeRig(key) or false
        local source=not id and M.source(variant,style)
        if source then
            local data=metadata(style);local bones={}
            for i,name in ipairs(data.names) do
                local track=source.tracks[name:lower()]
                bones[i]={track.rotation.raw,track.translation.raw,track.rotation.n,data.parents[i]}
            end
            local ok,made=pcall(makeRig,key,bones,data.root,data.hands,data.blades)
            id=ok and made or false
            if id then sources[key]=nil end
            print('[PS3Oars] '..key..' '..(id and 'native '..id or 'in Lua: '..tostring(made)))
        end
        rigs[key]=id
    end
    return id
end
function M.new()
    local self={}
''')
e.once('''        if t>=1 then self.from=nil end
        return M.blades(self.pose,style),time>=(self.warmup or time)
    end
    return self
''', '''        if t>=1 then self.from=nil end
        return M.blades(self.pose,style),time>=(self.warmup or time)
    end
    -- One step of update, then the middle of the wet part of each blade in the world:
    -- left x, y, right x, y; nil for a dry blade, and for both while at rest.
    function self:water(mode,phase,serial,time,blend,variant,absoluteTime,style,level,object,width,height)
        local id=makeRig and absoluteTime and rigOf(variant,style)
        if not id then
            if self.pose==true then self:reset() end
            local blades,ready=self:update(mode,phase,serial,time,blend,variant,absoluteTime,style)
            if not (ready and (mode~='idle' or self.from)) then return end
            local wet={}
            for side,points in ipairs(blades) do
                local worldPoints={}
                for _,p in ipairs(points) do
                    local v=object.position+object.rotation*util.vector3(p[1]*width,p[2]*width,p[3]*height)
                    worldPoints[#worldPoints+1]={v.x,v.y,v.z}
                end
                wet[side]=M.contact(worldPoints,level) or false
            end
            local a,b=wet[1],wet[2]
            return a and a.x or nil,a and a.y or nil,b and b.x or nil,b and b.y or nil
        end
        if self.style~=style or self.pose and self.pose~=true then self:reset();self.style=style end
        local keep=false
        if self.serial~=serial then
            keep=blend and self.pose and self.mode~=mode or false
            self.from=keep or nil
            self.at=time;self.mode=mode;self.serial=serial
            if not self.pose then self.warmup=time+.25 end
        end
        local t=clamp((time-(self.at or time))/.25,0,1)
        local weight=self.from and t<1 and (1-math.cos(math.pi*t))/2 or nil
        self.pose=true
        if t>=1 then self.from=nil end
        self.motion=self.motion or makeMotion()
        if time>=(self.warmup or time) and (mode~='idle' or self.from) then
            return self.motion(id,absoluteTime,keep,weight,level,object.position,object.rotation,width,height)
        end
        self.motion(id,absoluteTime,keep,weight)
    end
    return self
''')
e.once('''local profiles=require('scripts.Watercraft.rowing-profiles')
''', '''local profiles=require('scripts.Watercraft.rowing-profiles')
local util=require('openmw.util')
''')
e.save()

e = Edit('watercraft/content/scripts/Watercraft/oar-ripples.lua')
e.once('''local npc=types.NPC.record(actor);local race=types.NPC.races.records[npc.race]''',
    '''local npc=types.NPC.record(actor);local race=oarMath.race(npc.race)''')
e.once('''    local blades,ready=crew.motion:update(data.mode,phase,data.serial,now,
        require('scripts.Watercraft.rowing').blendEnabled(),variant,clip.start+phase*clip.duration,data.pose)
    local contacts={false,false}
    if not ready or data.mode=='idle' and not crew.motion.from then return contacts end
    local level=boat.cell.waterLevel or 0
    local yaw=heel.yaw(boat);local c,s=math.cos(yaw),math.sin(yaw)
    for side,points in ipairs(blades) do
        local worldPoints={}
        for _,p in ipairs(points) do
            local v=actor.position+actor.rotation*util.vector3(p[1]*width,p[2]*width,p[3]*height)
            worldPoints[#worldPoints+1]={v.x,v.y,v.z}
        end
        local q=oarMath.contact(worldPoints,level)
        if q then local dx,dy=q.x-boat.position.x,q.y-boat.position.y;contacts[side]={x=c*dx-s*dy,y=s*dx+c*dy} end
    end
    return contacts
''', '''    local lx,ly,rx,ry=crew.motion:water(data.mode,phase,data.serial,now,
        require('scripts.Watercraft.rowing').blendEnabled(),variant,clip.start+phase*clip.duration,data.pose,
        boat.cell.waterLevel or 0,actor,width,height)
    local contacts={false,false}
    if not (lx or rx) then return contacts end
    local yaw=heel.yaw(boat);local c,s=math.cos(yaw),math.sin(yaw)
    local at=boat.position
    if lx then local dx,dy=lx-at.x,ly-at.y;contacts[1]={x=c*dx-s*dy,y=s*dx+c*dy} end
    if rx then local dx,dy=rx-at.x,ry-at.y;contacts[2]={x=c*dx-s*dy,y=s*dx+c*dy} end
    return contacts
''')
e.save()

e = Edit('watercraft/content/scripts/Watercraft/player.lua')
e.once('''local npc=types.NPC.record(self);local race=types.NPC.races.records[npc.race]''',
    '''local npc=types.NPC.record(self);local race=oarMath.race(npc.race)''')
e.once('''        local blades,ready=oarMotion:update(rowing.mode,rowing:sample(),rowing.plays,core.getSimulationTime(),require('scripts.Watercraft.rowing').blendEnabled(),variant,clipTime,rowing.profile.id)
        local level=boat.cell.waterLevel or 0
        local yaw=heel.yaw(boat);local c,s=math.cos(yaw),math.sin(yaw)
        if ready and (rowing.mode~='idle' or oarMotion.from) then
            for side,points in ipairs(blades) do
                local worldPoints={}
                for _,p in ipairs(points) do
                    local v=self.position+self.rotation*util.vector3(p[1]*width,p[2]*width,p[3]*height)
                    worldPoints[#worldPoints+1]={v.x,v.y,v.z}
                end
                local q=oarMath.contact(worldPoints,level)
                if q then
                    local dx,dy=q.x-boat.position.x,q.y-boat.position.y
                    contacts[side]={x=c*dx-s*dy,y=s*dx+c*dy}
                end
            end
        end
''', '''        local lx,ly,rx,ry=oarMotion:water(rowing.mode,rowing:sample(),rowing.plays,core.getSimulationTime(),
            require('scripts.Watercraft.rowing').blendEnabled(),variant,clipTime,rowing.profile.id,
            boat.cell.waterLevel or 0,self,width,height)
        if lx or rx then
            local yaw=heel.yaw(boat);local c,s=math.cos(yaw),math.sin(yaw)
            local at=boat.position
            if lx then local dx,dy=lx-at.x,ly-at.y;contacts[1]={x=c*dx-s*dy,y=s*dx+c*dy} end
            if rx then local dx,dy=rx-at.x,ry-at.y;contacts[2]={x=c*dx-s*dy,y=s*dx+c*dy} end
        end
''')
e.save()

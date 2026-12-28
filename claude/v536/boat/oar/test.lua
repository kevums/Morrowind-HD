-- arg: 5.35 scripts, 5.36 scripts, content folder, seed, frames per rower, [mutant]
local old,new,content,seed,frames=arg[1],arg[2],arg[3],tonumber(arg[4]),tonumber(arg[5])
math.randomseed(seed)
local opened=0
-- One script environment: its own copies of the modules, as in the game.
local function script(folders,native)
    local loaded={['openmw.util']={vector3=vector3},
        ['openmw.vfs']={open=function(path)
            opened=opened+1
            local p=assert(io.popen('find "'..content..'" -ipath "'..content..'/'..path..'"')):read('l')
            return io.open(assert(p,path),'rb')
        end},
        ['openmw.core']=native and {ps3OarRig=ps3OarRig,ps3OarMotion=ps3OarMotion} or {}}
    local env=setmetatable({print=function() end},{__index=_G})
    env.require=function(name)
        if loaded[name]==nil then
            local file=name:gsub('^scripts%.Watercraft%.','')..'.lua'
            local f
            for _,folder in ipairs(folders) do f=io.open(folder..'/'..file,'rb');if f then break end end
            local text=assert(f,name):read('a');f:close()
            loaded[name]=assert(load(text,'@'..file,'t',env))()
        end
        return loaded[name]
    end
    return env
end
local before=script({old},false)
local changed=script({new,old},true)
local plain=script({new,old},false)
-- 5.35's own loop around oar-motion.lua (player.lua and oar-ripples.lua have the same one).
local function water535(math535,motion,mode,phase,serial,time,blend,variant,absolute,style,level,object,width,height)
    local blades,ready=motion:update(mode,phase,serial,time,blend,variant,absolute,style)
    local contacts={}
    if ready and (mode~='idle' or motion.from) then
        for side,points in ipairs(blades) do
            local worldPoints={}
            for _,p in ipairs(points) do
                local v=object.position+object.rotation*vector3(p[1]*width,p[2]*width,p[3]*height)
                worldPoints[#worldPoints+1]={v.x,v.y,v.z}
            end
            contacts[side]=math535.contact(worldPoints,level)
        end
    end
    local a,b=contacts[1],contacts[2]
    return a and a.x,a and a.y,b and b.x,b and b.y
end
local oars=before.require('scripts.Watercraft.oar-motion')
local profiles=before.require('scripts.Watercraft.rowing-profiles')
local fresh,lua=changed.require('scripts.Watercraft.oar-motion'),plain.require('scripts.Watercraft.oar-motion')
local styles={'bench_low','standing_row','canoe_row','canoe_row_right'}
local variants={'xbase_anim','xbase_anim_female','xbase_animkna'}
local modes={'idle','forward','reverse','left','right','reverse_left','reverse_right'}
local total,wet,blends,both,dry=0,0,0,0,0
for _,style in ipairs(styles) do for _,variant in ipairs(variants) do
    local a,b,c=oars.new(),fresh.new(),lua.new()
    local time,serial,mode,clip,pose=math.random()*1000,1,'idle',0,style
    local object={position=vector3(142835+math.random()*900,38590+math.random()*900,20+math.random()*60)}
    local width,height,level=.8+math.random()*.5,.8+math.random()*.4,0
    for frame=1,frames do
        time=time+.001+math.random()^3*.2
        if math.random()<.04 then
            serial=serial+1
            if math.random()<.9 then mode=modes[math.random(#modes)] end
            if math.random()<.05 then pose=styles[math.random(#styles)] elseif math.random()<.1 then pose=style end
            clip=math.random()*2.4
        end
        if math.random()<.004 then a:reset();b:reset();c:reset() end
        object.rotation=rotation((math.random()-.5)*.3,(math.random()-.5)*.3,math.random()*6.3)
        local range=profiles.get(pose).clips[mode]
        clip=(clip+.016)%range.duration
        local absolute=range.start+clip
        if math.random()<.02 then absolute=range.start+(math.random()<.5 and 0 or range.duration) end
        level=20+math.random()*60-(math.random()<.3 and 60 or 0)
        local blend=math.random()<.95
        local call={mode,clip/range.duration,serial,time,blend,variant,absolute,pose,level,object,width,height}
        local x1,y1,x2,y2=water535(oars,a,table.unpack(call))
        local n1,m1,n2,m2=b:water(table.unpack(call))
        local l1,k1,l2,k2=c:water(table.unpack(call))
        if (x1 or false)~=(n1 or false) or (y1 or false)~=(m1 or false) or (x2 or false)~=(n2 or false) or (y2 or false)~=(m2 or false) then
            error(string.format('native differs: %s %s %s frame %d mode %s: %s %s %s %s / %s %s %s %s',style,pose,variant,frame,mode,
                tostring(x1),tostring(y1),tostring(x2),tostring(y2),tostring(n1),tostring(m1),tostring(n2),tostring(m2)))
        end
        if (x1 or false)~=(l1 or false) or (y1 or false)~=(k1 or false) or (x2 or false)~=(l2 or false) or (y2 or false)~=(k2 or false) then
            error('scripts differ: '..style..' '..variant..' frame '..frame)
        end
        assert((a.from and true or false)==(b.from and true or false),'blend state')
        total=total+1
        if x1 or x2 then wet=wet+1 else dry=dry+1 end
        if x1 and x2 then both=both+1 end
        if a.from then blends=blends+1 end
    end
end end
assert(wet>total/6 and dry>total/12 and blends>total/20 and both>total/40,string.format('poor cover %d %d %d %d %d',total,wet,dry,blends,both))
print(string.format('seed %d: %d frames, %d wet, %d with both blades, %d while blending: all equal',seed,total,wet,both,blends))

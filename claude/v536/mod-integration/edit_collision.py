"""collision.lua of 5.35 -> 5.36: native sweeps over the triangles near the hull. Every edit names its text once."""
from pathlib import Path
HERE = Path(__file__).resolve().parent
NAME = 'USRDIR/userdata/openmw/watercraft/content/scripts/Watercraft/collision.lua'
text = (HERE.parent / 'work/stage535' / NAME).read_bytes().decode().replace('\r\n', '\n')


def once(old, new):
    global text
    assert text.count(old) == 1, (text.count(old), old)
    text = text.replace(old, new)


# --- escape.build: a native caller names the segments that hit; the rest of the walk is the same ---
once('''function M.build(cfg,origin,target,cast,layers,depth)
''', '''-- each(visit), optional: calls visit(a,b,key,hit) for the segments below that
-- hit something, in this order, with their first hit.
function M.build(cfg,origin,target,cast,layers,depth,each)
''')
once('''    local function segment(a,b,key)
        local length=distance(a,b)
''', '''    local function segment(a,b,key,known)
        local length=distance(a,b)
''')
once('''            local hit=cast(start,b)
            if not hit then break end
            add(key,hit)
''', '''            local hit=known or cast(start,b)
            known=nil
            if not hit then break end
            add(key,hit)
''')
once('''    for zi,layer in ipairs(layers) do
        local z,hull=layer.z,layer.hull
        for i,a in ipairs(hull) do
            local b=hull[i%#hull+1]
            segment(physics.point(origin''', '''    if each then each(segment);return ctx end
    for zi,layer in ipairs(layers) do
        local z,hull=layer.z,layer.hull
        for i,a in ipairs(hull) do
            local b=hull[i%#hull+1]
            segment(physics.point(origin''')

# --- engine calls ---
once('''local boatSamples,lastPulseKiB=0,0
''', '''-- 5.36: sweeps of the whole hull over the few triangles near it. The engine
-- skips the segments that certainly meet none of them; every other segment is
-- the same ray as before, in the same order. The token names one move: the
-- triangles serve that move only.
local function coreCall(name)
    local ok,call=pcall(function() return require('openmw.core')[name] end)
    return ok and type(call)=='function' and call or nil
end
local openScope,makeSweep,castNear=coreCall('ps3HullScope'),coreCall('ps3HullSweep'),coreCall('ps3HullNear')
if not (castHull and openScope and makeSweep and castNear) then openScope,makeSweep,castNear=nil,nil,nil end
local hullStats=openScope and coreCall('ps3HullStats')
local token=0
local function begin(a,b)
    token=openScope and openScope(b.x-a.x,b.y-a.y) or 0
end
local boatSamples,lastPulseKiB=0,0
''')
once('''            boatSamples,tostring(M.nativeHull),count,kb))
''', '''            boatSamples,tostring(M.nativeHull),count,kb))
        if hullStats then
            print(string.format('[PS3Hull] scope moves=%d segments=%d rays=%d sets=%d largest=%d crowded=%d doubts=%d ms=%.2f',hullStats()))
        end
''')
once('''    if boatSamples%24==0 then lastPulseKiB=0 end
    local kb=boatStep(count,lastPulseKiB)
    if lastPulseKiB==0 or kb<lastPulseKiB or kb-lastPulseKiB>=768 then lastPulseKiB=kb end
''', '''    local kb
    if openScope then
        -- A sweep leaves next to no garbage, however many segments it tests:
        -- the engine's own collector step each frame is enough.
        kb=(boatSamples==0 or (boatSamples+1)%120==0) and boatStep(0,0) or 0
    else
        if boatSamples%24==0 then lastPulseKiB=0 end
        kb=boatStep(count,lastPulseKiB)
        if lastPulseKiB==0 or kb<lastPulseKiB or kb-lastPulseKiB>=768 then lastPulseKiB=kb end
    end
''')
once('''        local hit=castHull(boat,mask,a.x,a.y,a.z,b.x,b.y,b.z)
        return hullHit(a,b,boat,hit)
''', '''        local hit
        if token~=0 then hit=castNear(boat,mask,token,a.x,a.y,a.z,b.x,b.y,b.z)
        else hit=castHull(boat,mask,a.x,a.y,a.z,b.x,b.y,b.z) end
        return hullHit(a,b,boat,hit)
''')

# --- the withdrawal walk of one segment, also from a hit that is known already ---
once('''local function ray(a,b,boat,key,withdrawal)
    local hit=rawRay(a,b,boat)
    if not hit or not withdrawal then return hit end
    local dx''', '''local function beyondOld(a,b,boat,key,withdrawal,hit)
    local dx''')
once('''        hit=rawRay({x=p.x+dx*.05,y=p.y+dy*.05,z=p.z+dz*.05},b,boat)
        if not hit then return nil end
    end
    return hit
end
''', '''        hit=rawRay({x=p.x+dx*.05,y=p.y+dy*.05,z=p.z+dz*.05},b,boat)
        if not hit then return nil end
    end
    return hit
end
local function ray(a,b,boat,key,withdrawal)
    local hit=rawRay(a,b,boat)
    if not hit or not withdrawal then return hit end
    return beyondOld(a,b,boat,key,withdrawal,hit)
end
''')

# --- one list of offsets for both natives; the native sweep and what its numbers mean ---
once('''-- An axis translation keeps each material point on exactly one
-- world line even after conversion to native single-precision vectors.
local function clearPerimeter(a,b,boat)
''', '''--SWEEP--
-- An axis translation keeps each material point on exactly one
-- world line even after conversion to native single-precision vectors.
local function clearPerimeter(a,b,boat)
    local sweep=getSweep and getSweep()
    if sweep then
        local first=1
        while first<=sweep.perimeter do
            local tested,index,hit=sweep.run(boat,mask,token,a.x,a.y,a.z,math.cos(a.yaw),math.sin(a.yaw),
                b.x,b.y,b.z,math.cos(b.yaw),math.sin(b.yaw),first,sweep.perimeter)
            M.casts=M.casts+tested
            if index==0 then return true end
            local _,from,to=segment(index,a,b)
            if hullHit(from,to,boat,hit) then return false end
            first=index+1
        end
        return true
    end
''')
start = text.index('local function buildPlan()\n')
end = text.index('    return makePlan(offsets,perimeter)\nend\n')
offsets = text[start:end]
text = text[:start] + 'local function buildPlan()\n    return makePlan(hullOffsets())\nend\n' + text[end + len('    return makePlan(offsets,perimeter)\nend\n'):]
offsets = offsets.replace('local function buildPlan()\n', '''-- Every segment of one check, in the solver's order: perimeter points, each
-- swept between the two poses, then pairs across the hull at the second pose.
local function hullOffsets()
''') + '    return offsets,perimeter\nend\n'
once('--SWEEP--\n', offsets + '''-- Segment `index` of that list between two poses, as the checks below make it:
-- key, ends, and for a perimeter point its place, height and outline.
local function segment(index,from,to)
    local point=projector(to)
    local perimeter=0
    if not cfg.levelHulls then
        local n=#cfg.levels
        if index<=#points*n then
            local i=math.floor((index-1)/n)
            local xy,z=points[i+1],cfg.levels[index-i*n]
            return 'P',projector(from)(xy[1],xy[2],z),point(xy[1],xy[2],z),xy,z,cfg.hull
        end
        index=index-#points*n
    else
        for _,layer in ipairs(layers) do
            local xy=layer.points[index]
            if xy then return 'P',projector(from)(xy[1],xy[2],layer.z),point(xy[1],xy[2],layer.z),xy,layer.z,layer.hull end
            index=index-#layer.points
        end
    end
    for zi,layer in ipairs(layers) do
        local z,hull=layer.z,layer.hull
        local a=hull[index]
        if a then
            local b=hull[index%#hull+1]
            return 'E'..index..'_'..zi,point(a[1],a[2],z),point(b[1],b[2],z)
        end
        index=index-#hull
        local slice=layer.slices[index]
        if slice then return 'S'..index..'_'..zi,point(slice[1],slice[3],z),point(slice[2],slice[3],z) end
        index=index-#layer.slices
    end
    local xy=depthPoints[index]
    return 'D'..index,point(xy[1],xy[2],4-(cfg.waterOffset or 0)),
        point(xy[1],xy[2],-cfg.draft-cfg.clearance-(cfg.waterOffset or 0))
end
local sweeps=setmetatable({},{__mode='k'})
local getSweep=makeSweep and function()
    local sweep=sweeps[layers]
    if sweep==nil then
        local ok,made=pcall(function()
            local offsets,perimeter=hullOffsets()
            local run,path=makeSweep(offsets,perimeter)
            return {run=run,path=path,perimeter=perimeter,count=perimeter+(#offsets/3-perimeter)/2}
        end)
        sweep=ok and type(made.run)=='function' and type(made.path)=='function' and made or false
        sweeps[layers]=sweep
        print('[PS3HullSweep] active='..tostring(sweep~=false))
    end
    return sweep
end or nil
''')

# --- one check ---
once('''local function ordered(a,b,boat,withdrawal,pathClear)
''', '''-- quiet: the caller only asks whether the way is clear, so nothing more is
-- worked out about the segment that stops it.
local function swept(sweep,a,b,boat,withdrawal,pathClear,quiet)
    M.lastBlock=nil
    M.casts=0
    local steps=physics.sweepSteps(a,b)
    local start=pathClear and not withdrawal and sweep.perimeter+1 or 1
    local sub,first=1,start
    while true do
        -- All the steps in one call, from segment `first` of step `sub` on.
        local tested,at,index,hit=sweep.path(boat,mask,token,a.x,a.y,a.z,a.yaw,b.x,b.y,b.z,b.yaw,steps,sub,first,start)
        M.casts=M.casts+tested
        if index==0 then return true,'CLEAR' end
        if quiet and not withdrawal and not cargoRay.attached(hit.hitObject) then return false end
        local previous=at==1 and a or physics.interpolate(a,b,(at-1)/steps)
        local p=at==steps and b or physics.interpolate(a,b,at/steps)
        local key,from,to,xy,level,hull=segment(index,previous,p)
        hit=hullHit(from,to,boat,hit)
        if hit and withdrawal then hit=beyondOld(from,to,boat,key,withdrawal,hit) end
        if hit then
            if quiet then return false end
            if xy then return blocked('HULL',hit,key,from,to,hullEdge(hull,xy,level,projector(p))) end
            local kind=key:sub(1,1)
            if kind=='D' then return blocked('SHALLOW',hit,key,from,to) end
            hit=enteringFace(hit,previous,p,boat,withdrawal)
            if kind=='E' then return blocked('HULL',hit,key,from,to,from,to) end
            return blocked('HULL',hit,key,from,to)
        end
        sub,first=at,index+1
    end
end
local function ordered(a,b,boat,withdrawal,pathClear,quiet)
    local sweep=getSweep and boat and getSweep()
    if sweep then return swept(sweep,a,b,boat,withdrawal,pathClear,quiet) end
''')
once('''function M.check(a,b,boat,withdrawal)
    return ordered(a,b,boat,withdrawal,false)
end
''', '''function M.check(a,b,boat,withdrawal)
    begin(a,b)
    return ordered(a,b,boat,withdrawal,false)
end
-- For escape.build: the segments at one pose that hit something.
local function hitsAt(origin,boat,visit)
    local sweep=getSweep()
    local x,y,z,c,s=origin.x,origin.y,origin.z,math.cos(origin.yaw),math.sin(origin.yaw)
    local first,count=sweep.perimeter+1,sweep.count
    while first<=count do
        local tested,index,hit=sweep.run(boat,mask,token,x,y,z,c,s,x,y,z,c,s,first,count)
        M.casts=M.casts+tested
        if index==0 then return end
        local key,a,b=segment(index,origin,origin)
        hit=hullHit(a,b,boat,hit)
        if hit then visit(a,b,key,hit) end
        first=index+1
    end
end
''')
once('''    M.contactProbe=nil
    local casts=0
    local recovery
''', '''    M.contactProbe=nil
    begin(from,target)
    local casts=0
    local recovery
''')
once('''                    local clear=M.check(slide,slide,boat)
''', '''                    local clear=ordered(slide,slide,boat,nil,false,true)
''')
# these ask only for yes or no
once('''    local function probe(a,b,withdrawal,pathClear)
''', '''    local function probe(a,b,withdrawal,pathClear,quiet)
''')
once('''        local ok,reason,hit=ordered(a,b,boat,withdrawal,pathClear)
''', '''        local ok,reason,hit=ordered(a,b,boat,withdrawal,pathClear,quiet)
''')
once('if clear and probe(origin,slide) then', 'if clear and probe(origin,slide,nil,nil,true) then')
once('                if probe(origin,slide) then', '                if probe(origin,slide,nil,nil,true) then')
once('and probe(origin,candidate,withdrawal) then', 'and probe(origin,candidate,withdrawal,nil,true) then')
once('if probe(origin,middle,nil,pathClear) then', 'if probe(origin,middle,nil,pathClear,true) then')
once('if probe(adjusted,translation) then', 'if probe(adjusted,translation,nil,nil,true) then')
once('''            local withdrawal=escape.build(cfg,origin,candidate,function(a,b) return rawRay(a,b,boat) end,layers,depthPoints)
''', '''            local withdrawal=escape.build(cfg,origin,candidate,function(a,b) return rawRay(a,b,boat) end,layers,depthPoints,
                getSweep and boat and getSweep() and function(visit) hitsAt(origin,boat,visit) end or nil)
''')

# --- sound: the same short rays without vectors, tables and options, over the triangles of the move just made ---
once('''        local b={x=a.x-normal.x*5,y=a.y-normal.y*5,z=a.z}
        local hit=cargoRay.cast(a,b,function(from,to,ignored)
            casts=casts+1
            return nearby.castRay(vec(from),vec(to),{collisionType=mask,ignore=ignored or boat})
        end,boat)
''', '''        local b={x=a.x-normal.x*5,y=a.y-normal.y*5,z=a.z}
        local hit
        if castNear and boat then
            local before=M.casts
            hit=rawRay(a,b,boat)
            casts=casts+M.casts-before
        else
            hit=cargoRay.cast(a,b,function(from,to,ignored)
                casts=casts+1
                return nearby.castRay(vec(from),vec(to),{collisionType=mask,ignore=ignored or boat})
            end,boat)
        end
''')
target = HERE / 'files' / NAME
target.write_bytes(text.replace('\n', '\r\n').encode())
print(len(text.splitlines()), 'lines')

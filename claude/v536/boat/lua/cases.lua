-- Codex's ps3HullRay calls `world` itself, so that is the function to replace.
local originalCast=world
world=function(a,b,opt)
    if quiet then
        local keep=trace;trace={}
        for i=1,#keep do trace[i]=true end   -- rays that only ask keep the numbering of 'at' cases
        local r=case=='random' and randomRay(a,b,opt) or originalCast(a,b,opt)
        trace=keep
        return r
    end
    if case=='random' then
        local mask=0
        if opt.ignore~=boat then for j=2,#opt.ignore do mask=mask*10+opt.ignore[j].id end end
        trace[#trace+1]={a.x,a.y,a.z,b.x,b.y,b.z,mask}
        return randomRay(a,b,opt)
    end
    return originalCast(a,b,opt)
end
nearby.castRay=world
local cases,total,worst,contacts,recoveries,reasons=0,0,0,0,0,{}
local function compare(model,a,b,kind,check,index)
    local function run(solver)
        solver.configure(model)
        case,trace,calls,singles,hitAt=kind,{},0,0,index
        local p,r,h
        if check then p,r,h=solver.check(a,b,boat)
        else p,r,h=solver.move(a,b,boat,630,.2) end
        if solver==control or not culls then assert(#trace==solver.casts,kind..' cast count changed') end
        return {pose=p,reason=r,hit=h,probe=solver.contactProbe,block=solver.lastBlock,casts=solver.casts},trace
    end
    local before,left=run(control)
    local after,right=run(candidate)
    -- In the game a probe that only asks for yes or no stops at the hit, without the rays and the block report
    -- behind it. 'full' runs those probes to their end (test.py), so there everything must agree.
    if culls and not check then
        before.block,after.block,before.casts,after.casts=nil,nil,nil,nil
    end
    -- 'own' saves the second cast of a segment that only the boat's chest or lantern would stop: fewer rays, never more.
    if scopeMode=='own' then
        assert(not check or after.casts<=before.casts,kind..' more rays')
        before.casts,after.casts=nil,nil
    end
    same(before,after,kind..' response')
    if not culls then
        assert(#left==#right,kind..' trace size')
        for i,s in ipairs(left) do assert(sameRay(s,right[i]),kind..' ray '..i) end
    end
    cases,total,worst=cases+1,total+#left,math.max(worst,#left)
    reasons[before.reason]=(reasons[before.reason] or 0)+1
    if check then return before end
    -- the sound probe after a contact
    if before.hit and before.hit.hitNormal and (before.hit.hitNormal.x~=0 or before.hit.hitNormal.y~=0) then
        case,trace=kind,{}
        local h1,n1=control.soundContact(before.pose,boat,before.hit.hitNormal)
        local t1=trace;trace={}
        local h2,n2=candidate.soundContact(before.pose,boat,before.hit.hitNormal)
        same(h1,h2,'sound');assert(n1==n2 or scopeMode=='own' and n2<n1,'sound casts '..n1..' '..n2)
        contacts=contacts+1
    end
    return before
end
local gondola
local x,y,z=140524.953,44531.191,42
local a=pose(x,y,z,.081534)
local b=pose(x+.306,y+4.745,z,.081534,105)
for _,m in ipairs(models) do
    if m.id=='dunmer_gondola' then gondola=m end
    for _,t in ipairs({b,a,pose(x,y,z,.14),pose(x+.00099,y,z,.081534),pose(x+.00101,y,z,.081534)}) do
        compare(m,a,t,'clear',true)
    end
    compare(m,a,pose(x,y+24,z,.081534),'clear')
end
assert(gondola)
compare(gondola,a,pose(x+4,y+65,z,.158,330),'clear')
if not culls then
    for _,i in ipairs({1,2,177,178,179,194,253,254,274}) do
        local result=compare(gondola,a,b,'at',true,i)
        assert(result.block and result.hit)
    end
    compare(gondola,a,a,'at',true,1)
    compare(gondola,a,b,'cargo',true)
    compare(gondola,a,b,'at',false,11)
end
compare(gondola,a,b,'loop',true)
planeY=y+188
compare(gondola,a,b,'cargo-clear',true)
compare(gondola,a,b,'cargo-wall',true)
planeY=nil
local box={hull={{-.75,-.75},{.75,-.75},{.75,.75},{-.75,.75}},levels={0,1},
    contactFriction=.025,contactRestitution=.015,contactIterations=3,contactSkin=.6,
    probeSpacing=2,hullWidth=1.5,hullLength=1.5,draft=.5,clearance=.2}
local zero=pose(0,0,0,0)
work=1.7
for _,kind in ipairs({'corner','wall','width','overlap','loop'}) do
    compare(box,zero,pose(3,3,0,.07,15,.4),kind)
end
local fixed=cases
seed=-- SEED
local budget=-- RAYS
total=0
while total<budget do
    local m=models[pick(#models)]
    local px,py,pz=rnd(-150000,150000),rnd(-150000,150000),rnd(-5,60)
    randomWorld(px,py,pz)
    local at=pose(px+rnd(-60,60),py+rnd(-60,60),pz,rnd(-3.2,3.2))
    for step=1,4 do
        local heading,speed=rnd(-3.2,3.2),rnd(0,1)^2*50
        if pick(3)>1 then heading=at.yaw+(pick(4)==1 and math.pi or 0) end
        local to=pose(at.x+math.sin(heading)*speed,at.y+math.cos(heading)*speed,pick(8)==1 and at.z+rnd(-2,2) or at.z,
            at.yaw+(pick(3)==1 and 0 or rnd(-.12,.12)))
        -- Exactly along one axis: the solver then tests the perimeter's whole path first.
        if pick(4)==1 then to.yaw,to.z=at.yaw,at.z;if pick(2)==1 then to.x=at.x else to.y=at.y end end
        to.vx,to.vy=(to.x-at.x)*20,(to.y-at.y)*20
        to.omega=(to.yaw-at.yaw)*20
        to.speed=speed*20
        local result=compare(m,at,to,'random',pick(9)==1)
        if type(result.pose)=='table' then
            local p=result.pose
            at={x=p.x,y=p.y,z=p.z,yaw=p.yaw,speed=p.speed or 0,vx=p.vx or 0,vy=p.vy or 0,omega=p.omega or 0}
        end
    end
end
local text={}
for k,v in pairs(reasons) do text[#text+1]=k..'='..v end
table.sort(text)
return string.format('%s: %d fixed and %d random cases, %d rays (most in one move %d), %d sound probes, %d sweeps, %d single, %s',
    scopeMode,fixed,cases-fixed,total,worst,contacts,sweeps,nears,table.concat(text,' '))

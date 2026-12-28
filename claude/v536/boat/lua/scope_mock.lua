-- 5.36's native calls for the host. 'full': every segment is cast, so both solvers must trace the same rays.
-- 'cull': segments that would miss are not cast, as in the game. 'own': nor those that only the boat's own chest or
-- lantern would stop, as in the game. 'off': the calls are missing (hull-scope-off).
local scopeMode='-- SCOPE'
local culls=scopeMode=='cull' or scopeMode=='own'
local sweeps,scopes,nears,open=0,0,0,0
local quiet=false
local cast35=core.ps3HullRay
if scopeMode~='off' then
    local token=0
    function core.ps3HullScope(dx,dy)
        assert(dx==dx and dy==dy)
        token=token+1;scopes=scopes+1
        return token
    end
    function core.ps3HullStats() return 1,2,3,4,5,6,7,8.5 end
    local function skip(ignored,mask,x1,y1,z1,x2,y2,z2)
        if not culls then return false end
        quiet=true
        local hit=cast35(ignored,mask,x1,y1,z1,x2,y2,z2)
        local list,seen={ignored},{}
        -- cargo-ray.lua gives up on an object that is hit although it is ignored, and at 32 of them. Bullet does
        -- neither; the 'loop' case does.
        while scopeMode=='own' and hit and (hit.hitObject==cargo or hit.hitObject==light)
            and not seen[hit.hitObject] and #list<32 do
            list[#list+1],seen[hit.hitObject]=hit.hitObject,true
            hit=world(point(x1,y1,z1),point(x2,y2,z2),{collisionType=mask,ignore=list})
            if not hit.hit then hit=nil end
        end
        quiet=false
        return not hit
    end
    function core.ps3HullNear(ignored,mask,t,x1,y1,z1,x2,y2,z2)
        assert(t==token and t>0,'stale token')
        nears=nears+1
        if skip(ignored,mask,x1,y1,z1,x2,y2,z2) then return nil end
        return cast35(ignored,mask,x1,y1,z1,x2,y2,z2)
    end
    function core.ps3HullSweep(v,n)
        assert(n>=0 and #v<=3072 and (#v-3*n)%6==0)
        local segments=n+(#v/3-n)/2
        local function run(ignored,mask,t,ax,ay,az,ac,as,bx,by,bz,bc,bs,first,last)
            assert(t==token and t>0,'stale token')
            assert(first>=1 and first%1==0 and last<=segments and last%1==0)
            sweeps=sweeps+1
            local count=0
            for index=first,last do
                local moving=index<=n
                local i=moving and 3*index-2 or 3*n+6*(index-n)-5
                local x,y,z=v[i],v[i+1],v[i+2]
                local x1,y1,z1
                if moving then x1,y1,z1=ax+ac*x+as*y,ay-as*x+ac*y,az+z
                else
                    x1,y1,z1=bx+bc*x+bs*y,by-bs*x+bc*y,bz+z
                    x,y,z=v[i+3],v[i+4],v[i+5]
                end
                local x2,y2,z2=bx+bc*x+bs*y,by-bs*x+bc*y,bz+z
                local dx,dy,dz=x1-x2,y1-y2,z1-z2
                if dx*dx+dy*dy+dz*dz>=.000001 then
                    count=count+1
                    if not skip(ignored,mask,x1,y1,z1,x2,y2,z2) then
                        local hit=cast35(ignored,mask,x1,y1,z1,x2,y2,z2)
                        if hit then return count,index,hit end
                    end
                end
            end
            return count,0,nil
        end
        -- All steps of a way; see Way and Hull::follow in HullScope.hpp.
        return run,function(ignored,mask,t,ax,ay,az,ayaw,bx,by,bz,byaw,steps,sub,first,start)
            assert(steps>=1 and steps%1==0 and sub>=1 and sub<=steps and (start==1 or start==n+1))
            local count=0
            local function pose(i)
                if i>=steps then return bx,by,bz,math.cos(byaw),math.sin(byaw) end
                if i<=0 then return ax,ay,az,math.cos(ayaw),math.sin(ayaw) end
                local f=i/steps
                local yaw=ayaw+(byaw-ayaw)*f
                return ax+(bx-ax)*f,ay+(by-ay)*f,bz,math.cos(yaw),math.sin(yaw)
            end
            for i=sub,steps do
                if first<=segments then
                    local x1,y1,z1,c1,s1=pose(i-1)
                    local x2,y2,z2,c2,s2=pose(i)
                    local tested,index,hit=run(ignored,mask,t,x1,y1,z1,c1,s1,x2,y2,z2,c2,s2,first,segments)
                    count=count+tested
                    if index~=0 then return count,i,index,hit end
                end
                first=start
            end
            return count,0,0,nil
        end
    end
end

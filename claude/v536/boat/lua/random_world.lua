-- Random obstacles: turned boxes, slopes, posts, and cargo fixed to the boat. A ray that starts inside a box meets
-- the face it leaves by, as in a triangle mesh.
local seed=1
local function rnd(a,b)
    seed=(seed*48271)%2147483647
    return a+(b-a)*(seed/2147483647)
end
local function pick(n) return math.floor(rnd(0,n))+1 end
local solids={}
local function boxHit(s,a,b)
    -- in the box's axes
    local c,k=s.c,s.s
    local ax,ay,az=a.x-s.x,a.y-s.y,a.z-s.z
    local bx,by,bz=b.x-s.x,b.y-s.y,b.z-s.z
    local p={c*ax-k*ay,k*ax+c*ay,az}
    local q={c*bx-k*by,k*bx+c*by,bz}
    local enter,leave,ei,li=-1,2,0,0
    for i=1,3 do
        local d=q[i]-p[i]
        local h=s.h[i]
        if d==0 then if math.abs(p[i])>h then return end
        else
            local t1,t2=(-h-p[i])/d,(h-p[i])/d
            if t1>t2 then t1,t2=t2,t1 end
            if t1>enter then enter,ei=t1,i end
            if t2<leave then leave,li=t2,i end
        end
    end
    if enter>leave then return end
    local t,i=enter,ei
    if enter<0 then t,i=leave,li end
    if t<0 or t>1 or i==0 then return end
    local n={0,0,0}
    n[i]=(q[i]-p[i])>0 and -1 or 1
    return t,c*n[1]+k*n[2],-k*n[1]+c*n[2],n[3]
end
local function planeHit(s,a,b)
    local da=a.z-(s.z+s.gx*(a.x-s.x)+s.gy*(a.y-s.y))
    local db=b.z-(s.z+s.gx*(b.x-s.x)+s.gy*(b.y-s.y))
    if (da>0)==(db>0) then return end
    local l=math.sqrt(1+s.gx^2+s.gy^2)
    return da/(da-db),-s.gx/l,-s.gy/l,1/l
end
local function randomRay(a,b,opt)
    local best,x,y,z,object=2
    for _,s in ipairs(solids) do
        local skip=false
        if opt.ignore~=boat then
            for _,o in ipairs(opt.ignore) do if o==s.object then skip=true end end
        end
        if not skip then
            local t,nx,ny,nz
            if s.h then t,nx,ny,nz=boxHit(s,a,b) else t,nx,ny,nz=planeHit(s,a,b) end
            if t and t<best then best,x,y,z,object=t,nx,ny,nz,s.object end
        end
    end
    if best>1 then return {hit=false} end
    return hit(a,b,best,object,x,y,z)
end
local function randomWorld(x,y,z)
    solids={}
    local function box(near,hx,hy,hz,object,dz)
        local yaw=pick(4)==1 and rnd(-3.2,3.2) or (pick(4)-1)*math.pi/2+rnd(-.1,.1)
        local at=rnd(-3.2,3.2)
        solids[#solids+1]={x=x+math.sin(at)*near,y=y+math.cos(at)*near,z=z+(dz or rnd(-30,20)),c=math.cos(yaw),s=math.sin(yaw),
            h={hx,hy,hz},object=object}
    end
    local n=pick(5)-1
    for i=1,n do
        local kind=pick(4)
        local object={id=100+i,kind=pick(2)==1 and 'container' or 'static',mwscript=pick(3)==1 and 'other' or nil}
        if kind==1 then box(rnd(90,260),rnd(100,400),rnd(4,60),60,object)     -- a dock or wall
        elseif kind==2 then box(rnd(20,220),rnd(1,9),rnd(1,9),90,object)       -- a post
        elseif kind==3 then box(rnd(60,240),rnd(20,90),rnd(20,90),rnd(4,40),object) -- a rock
        else solids[#solids+1]={x=x+rnd(-300,300),y=y+rnd(-300,300),z=z-rnd(5,70),gx=rnd(-.5,.5),gy=rnd(-.5,.5),object=pick(2)==1 and object or nil} end
    end
    if pick(3)==1 then box(rnd(0,60),8,14,10,cargo,8) end
    if pick(4)==1 then box(rnd(0,60),3,3,20,light,12) end
end

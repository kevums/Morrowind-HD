local ui=require('openmw.ui')
local util=require('openmw.util')
local M={}
local vec=util.vector2
local rgb=util.color.rgb
local white=ui.texture{path='white'}
local ink=rgb(0.14,0.105,0.08)
local floor=math.floor
local function rect(x,y,w,h,color)
    return {type=ui.TYPE.Image,props={position=vec(x,y),size=vec(w,h),resource=white,color=color}}
end
local function label(x,y,w,h,s,size,color)
    -- MyGUI uses #rrggbb as inline colour markup, and ## displays one #.
    return {type=ui.TYPE.Text,props={position=vec(x,y),size=vec(w,h),text=s:gsub('#','##'),textSize=size,
        textColor=color or ink,multiline=true,autoSize=false}}
end
function M.geometry(o)
    local screen=ui.screenSize()
    local w=floor(screen.x*({0.82,0.67,0.92})[o.view])
    local h=floor(screen.y*({0.65,0.52,0.78})[o.view])
    local x,y=floor((screen.x-w)*0.5),floor((screen.y-h)*({0.76,0.88,0.55})[o.view])
    if o.view==1 then
        w,h=floor(screen.y*(o.hold==1 and 0.78 or 1.01)),floor(screen.y*0.53)
        x=floor(screen.x*0.5+screen.y*(o.hold==1 and 1/12 or -0.05)-w/2)
        y=floor(screen.y*0.70-h/2)
    end
    local small=math.max(12,floor(screen.y*0.025))
    local fs=math.max(12,floor(small*({1,1.18,1.38,1.60,1.85})[o.font]))
    local margin=math.max(9,floor(w*0.025))
    local pw=floor(w/o.spread)
    local usable=h-3*small-2*margin-8
    return {x=x,y=y,w=w,h=h,fs=fs,pw=pw,margin=margin,small=small,
        cols=math.max(5,(pw-2*margin)/fs),rows=math.max(2,floor(usable/(fs*1.16)))}
end
local function short(s,n)
    if (utf8.len(s) or 0)<=n then return s end
    return s:sub(1,utf8.offset(s,n)-1)..'…'
end
function M.render(previous,model)
    local g=model.g
    local k=({0.56,0.69,0.80,0.90,1})[model.options.light]
    local paper=rgb(k*0.98,k*0.91,k*0.74)
    local gold=rgb(k*0.64,k*0.48,k*0.26)
    local margin,small=g.margin,g.small
    local c
    if model.options.view==1 then
        c={rect(0,0,g.w,g.h,paper)}
    else
        c={rect(0,0,g.w,g.h,rgb(0.22,0.12,0.08)),rect(4,3,g.w-8,g.h-9,gold),rect(6,4,g.w-12,g.h-14,paper)}
    end
    local function add(item) c[#c+1]=item end
    add(label(margin,margin/2,g.w-2*margin,small+4,short(model.title,math.max(8,floor(g.w/(small*0.8))-5)),small))
    add(rect(margin,margin/2+small+4,g.w-2*margin,1,gold))
    local top=margin+small+6
    if model.mode=='read' then
        if model.options.spread==2 then add(rect(g.pw-1,top,2,g.h-top-small-margin,gold)) end
        for i,s in ipairs(model.texts) do
            add(label((i-1)*g.pw+margin,top,g.pw-2*margin,g.h-top-small-margin,s,g.fs))
        end
    else
        add(label(margin,top,g.w-2*margin,g.h-top-small-margin,model.body,small+1))
    end
    add(label(margin,g.h-small-margin,g.w-2*margin,small+5,model.footer,small))
    local layout={layer='HUD',props={position=vec(g.x,g.y),size=vec(g.w,g.h)},content=ui.content(c)}
    if previous then previous.layout=layout; previous:update(); return previous end
    return ui.create(layout)
end
-- A leaf narrows toward the binding, turns over, then widens on the other side.
function M.turn(leaf,g,t,dir,spread,text,light)
    local center=spread==2 and g.pw or (dir==1 and 5 or g.w-5)
    local extent=spread==2 and g.pw-6 or g.w-10
    local side=(t<0.5 or spread==1) and dir or -dir
    local width=math.max(1,floor(extent*math.abs(math.cos(math.pi*t))))
    local sideX=center+(side==-1 and -width or 0)
    local k=(0.69+0.26*math.abs(math.cos(math.pi*t)))*({0.56,0.69,0.80,0.90,1})[light]
    local r=rect(g.x+sideX,g.y+g.margin+g.small+6,width,g.h-2*g.margin-2*g.small-8,rgb(k,k*0.90,k*0.73))
    r.layer='HUD'
    local x=g.margin-(side==-1 and extent-width or 0)
    r.content=ui.content{label(x,0,extent-2*g.margin,g.h-g.margin*2,text,g.fs)}
    if leaf then leaf.layout=r; leaf:update(); return leaf end
    return ui.create(r)
end
return M

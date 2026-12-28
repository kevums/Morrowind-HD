-- Emulator test copies only, never in a package. Times functions of the script that requires it.
local core=require('openmw.core')
local M={time={},count={},peak={},motionTime={},rays={},reasons={}}
local clock=core.getRealTime
function M.wrap(name,fn)
    M.time[name],M.count[name],M.peak[name]=0,0,0
    return function(...)
        local started=clock()
        local a,b,c,d,e,f=fn(...)
        local spent=clock()-started
        M.time[name]=M.time[name]+spent;M.count[name]=M.count[name]+1
        if spent>M.peak[name] then M.peak[name]=spent end
        return a,b,c,d,e,f
    end
end
function M.fields(prefix,object,names)
    for _,name in ipairs(names) do
        if type(object[name])=='function' then object[name]=M.wrap(prefix..name,object[name]) end
    end
end
function M.motion(seconds,rays,reason)
    M.motionTime[#M.motionTime+1]=seconds*1000;M.rays[#M.rays+1]=rays
    M.reasons[reason]=(M.reasons[reason] or 0)+1
end
function M.spread(list)
    local n=#list;if n==0 then return 'n=0' end
    local sum=0;for _,v in ipairs(list) do sum=sum+v end
    table.sort(list)
    local function at(q) return list[math.max(1,math.min(n,math.ceil(q*n)))] end
    return string.format('n=%d mean=%.2f p50=%.2f p95=%.2f p99=%.2f max=%.2f',n,sum/n,at(.5),at(.95),at(.99),list[n])
end
function M.clear()
    for name in pairs(M.count) do M.time[name],M.count[name],M.peak[name]=0,0,0 end
    M.motionTime,M.rays,M.reasons={},{},{}
end
function M.report(label)
    local names={}
    for name,n in pairs(M.count) do if n>0 then names[#names+1]=name end end
    table.sort(names,function(a,b) return M.time[a]>M.time[b] end)
    local line=''
    for _,name in ipairs(names) do
        -- name=calls/total ms/longest ms
        local item=string.format(' %s=%d/%.2f/%.2f',name,M.count[name],M.time[name]*1000,M.peak[name]*1000)
        if #line+#item>700 then print('[P536] SECTIONS label='..label..line);line='' end
        line=line..item
    end
    if line~='' then print('[P536] SECTIONS label='..label..line) end
    if #M.motionTime>0 then
        local text='';for reason,n in pairs(M.reasons) do text=text..' '..reason..'='..n end
        print('[P536] MOTION label='..label..' '..M.spread(M.motionTime)..text)
        local total=0;for _,v in ipairs(M.rays) do total=total+v end
        print('[P536] SEGMENTS label='..label..' '..M.spread(M.rays)..' total='..total)
    end
    M.clear()
end
return M

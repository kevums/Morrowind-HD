-- Emulator test copies only, never in a package. Opens MorrowRead at several headings, reads, presses R3 on the virtual pad; pictures of the spine.
local core=require('openmw.core')
local self=require('openmw.self')
local camera=require('openmw.camera')
local I=require('openmw.interfaces')
local types=require('openmw.types')
local clock=core.getRealTime
local function say(t) print('[P536] '..t) end
local function off(a,b) return (b-a+math.pi)%(2*math.pi)-math.pi end
local function yaw() return self.rotation:getYaw() end
local turn,pitch
local n=0
local function wait(s) local t=clock(); while clock()-t<s do coroutine.yield() end end
local function untilTrue(f,why) local t=clock(); while not f() do if clock()-t>25 then error('timeout '..why) end coroutine.yield() end end
local function pad(seq,s) n=n+1; say('PAD '..n..' '..seq); wait(s) end
local function shot(name) say('SHOT '..name); wait(3.5) end
local function face(want,tilt) turn,pitch=want,tilt; wait(0.8); turn,pitch=nil,nil; wait(0.3) end
local function state(label) say(string.format('YAW %s body=%.3f camera=%.3f mode=%s open=%s',label,yaw(),camera.getYaw(),tostring(camera.getMode()),tostring(I.MorrowRead.isOpen()))) end
local function open(label)
    state(label..'-before')
    core.sendGlobalEvent('UseItem',{object=types.Actor.inventory(self):find('morrowread'),actor=self})
    untilTrue(function() return I.MorrowRead.isOpen() end,'open'); wait(1.5); pad('b=A@0.6',3.5); state(label..'-reading')
end
local function shut() for _=1,5 do if not I.MorrowRead.isOpen() then break end; pad('b=B@0.5',3) end; untilTrue(function() return not I.MorrowRead.isOpen() end,'shut'); wait(0.5) end
local test=coroutine.create(function()
    untilTrue(function() return self.cell and types.Actor.inventory(self):find('morrowread') end,'book'); wait(8)
    if camera.getMode()~=camera.MODE.FirstPerson then camera.setMode(camera.MODE.FirstPerson); wait(1) end
    for i,p in ipairs({{1.2,0},{2.8,-0.35},{-1.9,0.3}}) do
        face(p[1],p[2]); open('h'..i); shot('page'..i)
        if i==1 then
            pad('b=RS@0.6',1); state('r3-on'); shot('message'); pad('rx=0.8@0.8',1.5); state('turned'); wait(3); pad('rx=-0.8@1.5',4); state('back'); pad('b=A@0.6',2); shot('menu'); pad('b=B@0.6',2)
            pad('b=RS@0.6',1); pad('rx=0.8@0.8',1.5); state('locked'); pad('b=RIGHT@0.6',1.5); shot('locked')
        end
        shut(); state('h'..i..'-shut')
    end
    say('DONE steps=1')
end)
return {engineHandlers={onFrame=function()
    if turn then self.controls.yawChange=off(yaw(),turn); self.controls.pitchChange=pitch-self.rotation:getPitch() end
    if coroutine.status(test)=='dead' then return end
    local ok,err=coroutine.resume(test)
    if not ok then say('FAIL '..tostring(err)) end
end}}

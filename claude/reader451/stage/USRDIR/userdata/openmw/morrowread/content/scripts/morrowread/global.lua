local I=require('openmw.interfaces')
local types=require('openmw.types')
local world=require('openmw.world')
local book='morrowread'
local props={'morrowread_hold_one','morrowread_hold_two','morrowread_strap'}
for _,grip in ipairs({'one','two'}) do
    props[#props+1]='morrowread_close_'..grip
    for _,prefix in ipairs({'','c_'}) do
        props[#props+1]='morrowread_s_'..prefix..grip
        for _,way in ipairs({'next','prev'}) do props[#props+1]='morrowread_st_'..prefix..grip..'_'..way end
    end
    for _,prefix in ipairs({'','close_'}) do
        for _,way in ipairs({'next','prev'}) do props[#props+1]='morrowread_turn_'..prefix..grip..'_'..way end
    end
end
local readingActor
local function supply(actor,id)
    local inv=types.Actor.inventory(actor)
    if not inv:find(id) then world.createObject(id):moveInto(inv) end
end
local function clean(actor)
    if readingActor==actor then readingActor=nil end
    local inv=types.Actor.inventory(actor)
    for _,id in ipairs(props) do
        local prop=inv:find(id)
        if prop then prop:remove() end
    end
end
local function open(obj,actor)
    if obj.recordId~=book or not types.Player.objectIsInstance(actor) then return end
    if not obj.parentContainer then obj:moveInto(types.Actor.inventory(actor)) end
    for _,id in ipairs(props) do supply(actor,id) end
    readingActor=actor
    actor:sendEvent('MorrowReadOpen')
    return false
end
I.ItemUsage.addHandlerForType(types.Book,open)
I.Activation.addHandlerForType(types.Book,open)
-- Some native controller profiles also bind Cross to Activate. A reader press
-- must not take the item on the table or start dialogue with a passing NPC.
for _,t in ipairs({types.Activator,types.Apparatus,types.Armor,types.Book,types.Clothing,
    types.Container,types.Creature,types.Door,types.Ingredient,types.Light,types.Lockpick,
    types.Miscellaneous,types.NPC,types.Potion,types.Probe,types.Repair,types.Weapon}) do
    I.Activation.addHandlerForType(t,function(_,actor)
        if readingActor==actor then return false end
    end)
end
local granted=false
local function playerReady(actor)
    if types.Player.objectIsInstance(actor) and not granted then
        supply(actor,book)
        granted=true
    end
end
return {
    engineHandlers={
        onPlayerAdded=playerReady,
        onSave=function() return granted end,
        onLoad=function(value) granted=value==true end,
    },
    eventHandlers={
        MorrowReadReady=playerReady,
        MorrowReadCleanup=clean,
        MorrowReadUse=function(actor)
            local obj=types.Actor.inventory(actor):find(book)
            if obj then open(obj,actor) end
        end,
    },
}

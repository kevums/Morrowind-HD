-- Emulator test copies only, never in a package. Moves the player and fills the pack for P536Pack.lua.
local core=require('openmw.core')
local types=require('openmw.types')
local util=require('openmw.util')
local world=require('openmw.world')
local async=require('openmw.async')
local laid
local kinds={{'Weapon',60},{'Armor',60},{'Clothing',40},{'Potion',30},{'Ingredient',30},{'Book',25},{'Miscellaneous',25}}
return {eventHandlers={
    P536_PackGoto=function(data)
        world.players[1]:teleport('',util.vector3(data.x,data.y,data.z),{rotation=data.pitch and util.transform.rotateZ(data.yaw or 0)*util.transform.rotateX(data.pitch) or util.transform.rotateZ(data.yaw or 0),onGround=false})
        print(string.format('[P536] GOTO %.1f %.1f %.1f',data.x,data.y,data.z))
    end,
    P536_PackMake=function(data)
        local player=world.players[1]
        if data.item then
            local object=world.createObject(data.item,data.count or 1)
            if data.soul then types.Item.itemData(object).soul=data.soul end
            object:moveInto(types.Actor.inventory(player))
            print('[P536] GIVEN '..data.item);player:sendEvent('P536_PackMade',{object=object})
            return
        end
        local object=world.createObject(data.id,1)
        object:teleport(player.cell,player.position+util.vector3(data.dx or 0,data.dy or 150,20),{onGround=true})
        local bag=data.npc and types.Actor.inventory(object) or types.Container.content(object)
        bag:resolve()
        local removed=0;for _,item in ipairs(bag:getAll()) do item:remove();removed=removed+1 end
        for _,good in ipairs(data.goods) do world.createObject(good[1],good[2]):moveInto(bag) end
        print(string.format('[P536] MADE %s removed=%d goods=%d',data.id,removed,#data.goods))
        player:sendEvent('P536_PackMade',{object=object})
    end,
    P536_PackLay=function(data)
        local player=world.players[1]
        if data.item=='longest scroll' then   -- one with a scroll bar
            local most=0
            for _,r in ipairs(types.Book.records) do if r.isScroll and (r.mwscript or '')=='' and #r.text>most then data.item,most=r.id,#r.text end end
            print(string.format('[P536] LONGEST %s letters=%d',data.item,most))
        end
        laid={item=data.item,object=world.createObject(data.item,1),had=types.Actor.inventory(player):countOf(data.item)}
        if data.owner then laid.object.owner.recordId=data.owner end
        laid.object:teleport(player.cell,player.position+util.vector3(40,60,20),{onGround=true})
        async:newUnsavableSimulationTimer(0.4,function() laid.object:activateBy(player) end)
    end,
    P536_PackTaken=function(data)
        local now=types.Actor.inventory(world.players[1]):countOf(laid.item)
        print(string.format('[P536] TAKEN %s %s %s ui=%s in-pack=%d on-ground=%d crime=%d',data.label,laid.item,now>laid.had and 'yes' or 'no',data.ui,now,laid.object:isValid() and laid.object.count or 0,types.Player.getCrimeLevel(world.players[1])))
    end,
    P536_PackLook=function(data)
        local function goods(object)
            local bag=object.type.inventory and object.type.inventory(object) or types.Container.content(object)
            local list,pieces={},0
            for _,item in ipairs(bag:getAll()) do list[#list+1]=item.recordId..'*'..item.count;pieces=pieces+item.count end
            table.sort(list)
            return string.format('pieces=%d stacks=%d %s',pieces,#list,table.concat(list,'|'):sub(1,600))
        end
        local player=world.players[1]
        if data.object and data.object:isValid() then
            local worn={}
            if types.Actor.objectIsInstance(data.object) then
                for slot,item in pairs(types.Actor.getEquipment(data.object)) do worn[#worn+1]=slot..'='..item.recordId end
                table.sort(worn)
            end
            local script=world.mwscript.getLocalScript(data.object)
            local profit=script and script.variables.minimumprofit
            print(string.format('[P536] SIDE %s %s %s profit=%s worn=%s',data.label,data.object.recordId,goods(data.object),tostring(profit),table.concat(worn,' ')))
        else
            print('[P536] SIDE '..data.label..' none')
        end
        local list={}
        for _,o in ipairs(player.cell:getAll()) do
            if types.Item.objectIsInstance(o) and o.count>0 then
                local far=(o.position-player.position):length()
                if far<700 then list[#list+1]=string.format('%s*%d@%d',o.recordId,o.count,math.floor(far)) end
            end
        end
        table.sort(list)
        print(string.format('[P536] GROUND %s items=%d %s',data.label,#list,table.concat(list,'|'):sub(1,600)))
    end,
    P536_PackFollow=function(data)
        local script='scripts/Watercraft/test-follower.lua'
        if not data.object:hasScript(script) then data.object:addScript(script) end
        data.object:sendEvent('WCF_TestFollow',{target=world.players[1]})
        print('[P536] FOLLOW '..data.object.recordId)
    end,
    P536_PackCurse=function(data)
        data.object=data.object or world.players[1]
        local spells=types.Actor.activeSpells(data.object)
        for _=1,data.times or 1 do spells:add({id='dread curse: strength',effects={0},stackable=true,ignoreResistances=true,ignoreReflect=true,ignoreSpellAbsorption=true,quiet=true}) end
        print(string.format('[P536] CURSE %s times=%d',data.object.recordId,data.times or 1))
    end,
    P536_PackDrink=function(data)   -- the person themselves drinks it, as the engine's own event does it
        local item=types.Actor.inventory(data.object):find(data.item)
        core.sendGlobalEvent('UseItem',{object=item,actor=data.object})
        print('[P536] DRINK '..data.object.recordId..' '..tostring(item))
    end,
    P536_PackGap=function(data)
        local one=data.object
        local mine=types.Actor.stats.attributes.strength(world.players[1])
        print(string.format('[P536] MINE %s strength=%.0f/%.0f damage=%.1f',data.label,mine.modified,mine.base,mine.damage))
        local strength,bag=types.Actor.stats.attributes.strength(one),types.Actor.inventory(one)
        print(string.format('[P536] GAP %s far=%.0f strength=%.0f/%.0f damage=%.0f load=%.1f capacity=%.1f potions=%d speed=%.0f',data.label,(one.position-world.players[1].position):length(),
            strength.modified,strength.base,strength.damage,types.Actor.getEncumbrance(one),types.Actor.getCapacity(one),bag:countOf('p_restore_strength_e'),types.Actor.getRunSpeed(one)))
    end,
    P536_PackFill=function(data)
        local bag=types.Actor.inventory(world.players[1])
        local given=0
        for _,kind in ipairs(kinds) do
            local records,left=types[kind[1]].records,kind[2]*(data.scale or 1)
            local every=math.max(1,math.floor(#records/left))
            for i=1,#records,every do
                local r=records[i]
                if left<=0 then break end
                if r.name~='' and not r.mwscript and r.icon~='' then
                    world.createObject(r.id,1):moveInto(bag);given=given+1;left=left-1
                end
            end
        end
        print('[P536] PACK given='..given)
        world.players[1]:sendEvent('P536_PackFilled',{given=given})
    end,
}}

-- Emulator test copies only, never in a package.
local util=require('openmw.util')
local world=require('openmw.world')
local core=require('openmw.core')
local paraded={}
local follower
local met={} -- everybody seen near the player (P536_Torches), for P536_Release
local shore,shores,rider,support={},0,{},{} -- what the mod's own scripts hear about the player's and the follower's footing
return {
    eventHandlers={
        P536_Goto=function(data)
            local player=world.players[1]
            player:teleport('',util.vector3(data.x,data.y,data.z),
                {rotation=util.transform.rotateZ(data.yaw or 0),onGround=false})
            print(string.format('[P536] GOTO %.1f %.1f %.1f',data.x,data.y,data.z))
        end,
        P536_Hour=function(data)
            local globals=world.mwscript.getGlobalVariables(world.players[1])
            if data.forward then world.advanceTime((data.hour-globals.gamehour)%24) else globals.gamehour=data.hour end
            print(string.format('[P536] HOUR %.2f',world.mwscript.getGlobalVariables(world.players[1]).gamehour))
        end,
        -- Everybody who belongs to nine squares of the map: there or hidden (-), with NPC Schedule's script (*), how far from the own place.
        P536_Folk=function(data)
            local types=require('openmw.types')
            local rows,n,there,with,away,hit={},0,0,0,0,0
            for dx=-1,1 do for dy=-1,1 do
                for _,npc in ipairs(world.getExteriorCell(data.gx+dx,data.gy+dy):getAll(types.NPC)) do
                    if npc:isValid() and npc~=world.players[1] and npc.recordId~='player' and not types.Actor.isDead(npc) then
                        local script,far=npc:hasScript('scripts/npcschedule_npc.lua'),(npc.position-npc.startingPosition):length()
                        n=n+1
                        if npc.enabled then there=there+1 end
                        if script then with=with+1 end
                        if npc:hasScript('scripts/ps3aura/actor_hit.lua') then hit=hit+1 end
                        if far>1500 then away=away+1 end
                        rows[#rows+1]=npc.recordId..(npc.enabled and '' or '-')..(script and '*' or '')..(far>300 and string.format('@%.0f',far) or '')
                    end
                end
            end end
            table.sort(rows)
            print(string.format('[P536] FOLK %s people=%d there=%d script=%d away=%d hit=%d %s',data.label or '',n,there,with,away,hit,table.concat(rows,' ')))
        end,
        -- What would the memory be if NPC Schedule took its script off the people the player has left? Only for measuring.
        P536_Release=function(data)
            local SCRIPT='scripts/npcschedule_npc.lua'
            local here,with,off,gone={},0,0,0
            for _,actor in ipairs(world.activeActors) do here[actor.id]=true end
            for id,npc in pairs(met) do
                if not npc:isValid() then gone=gone+1
                elseif npc:hasScript(SCRIPT) then
                    with=with+1
                    if not here[id] then npc:removeScript(SCRIPT);off=off+1 end
                end
            end
            print(string.format('[P536] RELEASE with=%d taken_off=%d not_loaded=%d',with,off,gone))
        end,
        -- The boats of one area with their chests: which chest stands where on the boat, and what is in it.
        P536_Chests=function(data)
            local types=require('openmw.types')
            local cell={getAll=function(_,kind)
                local all={}
                for dx=-1,1 do for dy=-1,1 do for _,o in ipairs(world.getExteriorCell(data.gx+dx,data.gy+dy):getAll(kind)) do all[#all+1]=o end end end
                return all
            end}
            local boats,rows,lanterns={},{},0
            for _,o in ipairs(cell:getAll(types.Activator)) do
                if (types.Activator.record(o).mwscript or ''):lower()=='wc_bridge' then
                    boats[#boats+1]=o
                    local q,s=o.position,o.startingPosition
                    print(string.format('[P536] BOAT %s %s at=%.1f,%.1f,%.1f from-home=%.1f,%.1f yaw=%.3f',data.label or '',o.recordId,q.x,q.y,q.z,q.x-s.x,q.y-s.y,o.rotation:getYaw()))
                end
            end
            for _,o in ipairs(cell:getAll(types.Light)) do if (types.Light.record(o).mwscript or ''):lower()=='wc_light' then lanterns=lanterns+1 end end
            for _,o in ipairs(cell:getAll(types.Container)) do
                if (types.Container.record(o).mwscript or ''):lower()=='wc_passenger' then
                    local boat
                    for _,b in ipairs(boats) do if not boat or (b.position-o.position):length()<(boat.position-o.position):length() then boat=b end end
                    local seen=boat and boat.rotation:inverse():apply(o.position-boat.position)
                    local holds={}
                    for _,item in ipairs(types.Container.content(o):getAll()) do holds[#holds+1]=item.recordId..'*'..item.count end
                    table.sort(holds)
                    rows[#rows+1]=string.format('%s on=%s place=%s boat=%s holds=%s',o.id,tostring(o.enabled),seen and string.format('%.0f,%.0f,%.0f',seen.x,seen.y,seen.z) or '-',
                        boat and boat.recordId or '-',#holds>0 and table.concat(holds,',') or '-')
                end
            end
            table.sort(rows)
            for _,row in ipairs(rows) do print('[P536] CHEST '..(data.label or '')..' '..row) end
            print(string.format('[P536] CHESTS %s boats=%d chests=%d lanterns=%d',data.label or '',#boats,#rows,lanterns))
        end,
        -- Gold into every boat chest of an area, 1, 2, 4 ... pieces: the sum says later whether anything was lost, and what was put together.
        P536_Fill=function(data)
            local types=require('openmw.types')
            local chests={}
            for _,o in ipairs(world.getExteriorCell(data.gx,data.gy):getAll(types.Container)) do
                if (types.Container.record(o).mwscript or ''):lower()=='wc_passenger' then chests[#chests+1]=o end
            end
            table.sort(chests,function(a,b) return a.id<b.id end)
            local gold=1
            for _,o in ipairs(chests) do world.createObject('gold_001',gold):moveInto(types.Container.content(o));gold=gold*2 end
            print(string.format('[P536] FILLED %s chests=%d gold=%d',data.label or '',#chests,gold-1))
        end,
        -- Who holds a light in the left hand here.
        -- The boats of one area and their lanterns: where each lantern hangs, seen from its boat (it has to stay the same).
        P536_Lamps=function(data)
            local types=require('openmw.types')
            local cell=world.getExteriorCell(data.gx,data.gy)
            local boats={}
            for _,o in ipairs(cell:getAll(types.Activator)) do
                if (types.Activator.record(o).mwscript or ''):lower()=='wc_bridge' then boats[#boats+1]=o end
            end
            local n=0
            for _,o in ipairs(cell:getAll(types.Light)) do
                if (types.Light.record(o).mwscript or ''):lower()=='wc_light' then
                    local boat
                    for _,b in ipairs(boats) do if not boat or (b.position-o.position):length()<(boat.position-o.position):length() then boat=b end end
                    local hangs=boat and boat.rotation:inverse():apply(o.position-boat.position)
                    n=n+1
                    print(string.format('[P536] LAMP %s id=%s enabled=%s off=%s at=%.1f,%.1f,%.1f boat=%s hangs=%s',data.label or '',o.id,tostring(o.enabled),
                        tostring(types.Light.record(o).isOffByDefault),o.position.x,o.position.y,o.position.z,boat and types.Activator.record(boat).name or '-',
                        hangs and string.format('%.1f,%.1f,%.1f',hangs.x,hangs.y,hangs.z) or '-'))
                end
            end
            print(string.format('[P536] LAMPS %s boats=%d lanterns=%d hour=%.2f',data.label or '',#boats,n,world.mwscript.getGlobalVariables(world.players[1]).gamehour))
        end,
        P536_Torches=function(data)
            local types=require('openmw.types')
            local names,people={},0
            for _,npc in ipairs(world.activeActors) do
                if types.NPC.objectIsInstance(npc) and npc~=world.players[1] then
                    people=people+1
                    met[npc.id]=npc
                    local held=types.Actor.getEquipment(npc,types.Actor.EQUIPMENT_SLOT.CarriedLeft)
                    if held and types.Light.objectIsInstance(held) then names[#names+1]=string.format('%s@%.0f',npc.recordId,(npc.position-world.players[1].position):length()) end
                end
            end
            print(string.format('[P536] TORCHES %s people=%d holding=%d %s',data.label or '',people,#names,table.concat(names,' ')))
        end,
        -- Into the thickest crowd of a cell (its name, or a grid square), a few steps from its middle, looking at it.
        P536_Crowd=function(data)
            local types=require('openmw.types')
            local player=world.players[1]
            local cell=data.cell and world.getCellByName(data.cell) or world.getExteriorCell(data.gx,data.gy)
            local all={}
            for _,npc in ipairs(cell:getAll(types.NPC)) do
                if npc:isValid() and npc.enabled and npc~=player and npc.recordId~='player' and not types.Actor.isDead(npc) then all[#all+1]=npc end
            end
            local best,most=nil,-1
            for _,one in ipairs(all) do
                local n=0
                for _,other in ipairs(all) do local d=(one.position-other.position):length();if d<1000 then n=n+1-d/2000 end end
                if n>most then best,most=one,n end
            end
            if not best then print('[P536] CROWD '..tostring(data.cell)..' nobody');return end
            local sum,count=util.vector3(0,0,0),0
            for _,other in ipairs(all) do if (best.position-other.position):length()<1000 then sum=sum+other.position;count=count+1 end end
            local middle=sum/count
            local step=util.vector3(best.position.x-middle.x,best.position.y-middle.y,0)
            step=step:length()>1 and step:normalize() or util.vector3(0,-1,0)
            local at=best.position+step*(data.back or 140)+util.vector3(0,0,20)
            local look=middle-at
            player:teleport(data.cell or '',at,{rotation=util.transform.rotateZ((math.atan2 or math.atan)(look.x,look.y)),onGround=true})
            local names={}
            for _,other in ipairs(all) do local d=(at-other.position):length();if d<2600 then names[#names+1]=string.format('%s@%.0f',other.recordId,d) end end
            table.sort(names)
            print(string.format('[P536] CROWD %s people=%d here=%d at=%.0f,%.0f,%.0f %s',data.cell or data.gx..','..data.gy,#all,count,at.x,at.y,at.z,table.concat(names,' ')))
        end,
        -- People (or creatures) of the given records in rows before the player, in the place of the last ones.
        P536_Parade=function(data)
            local player=world.players[1]
            for _,one in ipairs(paraded) do if one:isValid() then one:remove() end end
            paraded={}
            if #data.ids==0 then return end
            if data.cell then
                local cell,sum,count=world.getCellByName(data.cell),util.vector3(0,0,0),0
                for _,one in ipairs(cell:getAll(require('openmw.types').Static)) do sum=sum+one.position;count=count+1 end
                player:teleport(data.cell,sum/math.max(count,1)+util.vector3(0,0,data.up or 60),{rotation=util.transform.rotateZ(0),onGround=true})
                print(string.format('[P536] PARADE at %s statics=%d',data.cell,count))
                return
            end
            local at,yaw=player.position,player.rotation:getYaw()
            local cs,sn=math.cos(yaw),math.sin(yaw)
            local wide=data.wide or 4
            for i,id in ipairs(data.ids) do
                local ok,one=pcall(world.createObject,id,1)
                if ok then
                    local row,col=math.floor((i-1)/wide),(i-1)%wide
                    local forward,side=(data.near or 260)+row*(data.gap or 130),(col-(wide-1)/2)*(data.side or 85)+(row%2)*30
                    one:teleport(player.cell.name,at+util.vector3(side*cs+forward*sn,forward*cs-side*sn,10),{rotation=util.transform.rotateZ(yaw+math.pi),onGround=true})
                    paraded[#paraded+1]=one
                else print('[P536] PARADE cannot make '..id..' '..tostring(one)) end
            end
            print(string.format('[P536] PARADE %d %s',data.n or 0,table.concat(data.ids,'|')))
        end,
        P536_Summon=function(data)
            local model=require('scripts.Watercraft.models').get(data.id)
            local old=data.old
            if old and old:isValid() then old:teleport('',old.position+util.vector3(0,0,-9000),{rotation=old.rotation,onGround=false}) end
            local new=world.createObject(model.activatorId)
            local z=(world.players[1].cell.waterLevel or 0)+(model.waterOffset or 0)
            new:teleport('',util.vector3(data.x,data.y,z),{rotation=util.transform.rotateZ(data.yaw),onGround=false})
            if data.deck then   -- the ship: its deck is out of reach from the dock
                local p=require('scripts.Watercraft.physics').point({x=data.x,y=data.y,z=z,yaw=data.yaw},model.pilot.x,model.pilot.y,model.pilot.z)
                world.players[1]:teleport('',util.vector3(p.x,p.y,p.z+30),{onGround=false})
            end
            print(string.format('[P536] SUMMONED %s at %.1f %.1f %.1f pose=%s seats=%d',data.id,data.x,data.y,z,model.pilot.pose,model.seats))
        end,
        -- as Codex's rides did it
        P536_Guard=function(data)
            local guard=world.createObject('imperial guard',1)
            guard:teleport('',util.vector3(data.x,data.y,data.z),{onGround=false})
            guard:addScript('scripts/Watercraft/test-follower.lua')
            guard:sendEvent('WCF_TestFollow',{target=world.players[1]})
            follower=guard
            print('[P536] GUARD follows')
        end,
        -- Where the follower is, seen from the boat (its own axes) and from the player.
        P536_Who=function(data)
            local g,b,p=follower,data.boat,world.players[1]
            if not g or not g:isValid() or not g.cell then print('[P536] WHO '..data.label..' gone');return end
            local at=b.rotation:inverse()*(g.position-b.position)
            local now=core.getSimulationTime()
            local function age(t) return t.time and string.format('%.2f',now-t.time) or 'never' end
            print(string.format('[P536] WHO %s at=%.0f,%.0f,%.0f in-boat=%.0f,%.0f,%.0f from-player=%.0f player=%.0f,%.0f,%.0f',data.label,g.position.x,g.position.y,g.position.z,
                at.x,at.y,at.z,(g.position-p.position):length(),p.position.x,p.position.y,p.position.z))
            print(string.format('[P536] SHORE %s reports=%d age=%s left=%s dry=%s swims=%s places=%d rider=%s/%s epoch=%s support=%s aboard=%s settled=%s',data.label,shores,age(shore),tostring(shore.left),
                tostring(shore.dry),tostring(shore.swimming),#(shore.positions or {}),tostring(rider.ground),tostring(rider.swimming),tostring(rider.epoch),age(support),tostring(support.aboard),tostring(support.settled)))
        end,
        WTC_Shore=function(data) shore,shores=data,shores+1 end,
        WTP_RiderState=function(data) rider=data end,
        WTC_DeckSupport=function(data) support=data end,
        -- What stands on the boat: chests and lanterns, shown or hidden.
        P536_Fittings=function(data)
            local types=require('openmw.types')
            local found={}
            for _,kind in ipairs({types.Light,types.Container}) do
                for _,o in ipairs(data.boat.cell:getAll(kind)) do
                    if o:isValid() and (o.position-data.boat.position):length()<400 then
                        local script=(kind.record(o).mwscript or ''):lower()
                        if script=='wc_light' or script=='wc_passenger' then
                            found[#found+1]=string.format('%s=%s@%.0f',o.recordId,o.enabled and 'shown' or 'hidden',(o.position-data.boat.position):length())
                        end
                    end
                end
            end
            table.sort(found)
            print('[P536] FITTINGS '..data.label..' '..table.concat(found,' '))
        end,
        -- The deepest water in reach, for boats with a deep hull.
        P536_Deep=function(data)
            local at=world.players[1].position
            local best,where=1e9,nil
            for i=-9,9 do for j=-9,9 do
                local x,y=at.x+i*700,at.y+j*700
                local high=-1e9
                for a=0,7 do for _,r in ipairs({0,700,1400}) do
                    local px,py=x+r*math.cos(a*math.pi/4),y+r*math.sin(a*math.pi/4)
                    high=math.max(high,core.land.getHeightAt(util.vector3(px,py,0),world.players[1].cell))
                end end
                local cost=high+0.02*math.sqrt((x-at.x)^2+(y-at.y)^2)
                if cost<best then best,where=cost,{x=x,y=y,high=high} end
            end end
            print(string.format('[P536] DEEP %.1f %.1f highest ground %.1f',where.x,where.y,where.high))
            core.sendGlobalEvent('P536_Place',{x=where.x,y=where.y,yaw=data.yaw})
        end,
    },
}

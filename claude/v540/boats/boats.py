"""5.40, the boats: "Reset boat positions" in Mod Config (the owner's wish, 2026-12-23), and chests that stay with their boat.

Up to 5.39 the mod forgets a boat that is far away when a game is loaded, because its area is already put away then
(claude/v536/PROGRESS.md, 2026-12-23 11:09). It gets new, empty chests when the player comes back; the old ones stay behind.
An empty file watercraft/content/boat-storage-original brings that handling back; the page stays.

  go.py --patch claude/v540/boats/boats.py       test copies of the scripts
"""
from pathlib import Path

BASE = 'USRDIR/userdata/openmw/watercraft/content/'
S = 'scripts/Watercraft/'
# go.py runs this file as a text without a name
HERE = Path(globals().get('__file__') or 'H:/OpenMW PS3/claude/v540/boats/boats.py').resolve().parent
NEW = [S + 'areas.lua', S + 'settings-menu.lua', S + 'strays.lua']

CHANGES = {
    'Watercraft.omwscripts': [
        ("PLAYER: scripts/Watercraft/player.lua\n", "PLAYER: scripts/Watercraft/player.lua\nMENU: scripts/Watercraft/settings-menu.lua\n"),
    ],
    S + 'cargo.lua': [
        ("local core=require('openmw.core')\nlocal M={}\n", "local core=require('openmw.core')\nlocal areas=require('scripts.Watercraft.areas')\nlocal M={}\n"),
        ("""    if not valid(state.object) or state.capacity~=settings.capacity or""", """    if areas.on and state.object and not valid(state.object) then
        -- PS3: put away with its area, or not back yet. Only a chest that is in none of its places is gone.
        if state.visible==false or not force and not areas.near(target) then return end
        for _,q in ipairs({state.left or target,target,slot.boat.startingPosition}) do
            if not valid(state.object) then areas.bring(types.Container,q) end
        end
    end
    if not valid(state.object) or state.capacity~=settings.capacity or"""),
        ("""    if wasEnabled~=visible then state.object.enabled=visible end
""", """    if wasEnabled~=visible then state.object.enabled=visible end
    -- A hidden chest stays where it was hidden.
    if visible then state.left=nil
    elseif wasEnabled or not state.left then local q=state.object.position;state.left={x=q.x,y=q.y} end
"""),
        ("""function M.visible(slot,id)
""", """-- After sync(...,true): the chests wait for the next sync and do not go back to the place their scripts have in mind.
function M.hold(slot)
    for _,state in pairs(states(slot)) do
        local v=valid(state.object) and state.object.cell and bridge.variables(state.object)
        if v then v.ready=0 end
    end
end
function M.visible(slot,id)
"""),
    ],
    S + 'lights.lua': [
        ("local L=require('scripts.Watercraft.l10n')\nlocal M={}\n", "local L=require('scripts.Watercraft.l10n')\nlocal areas=require('scripts.Watercraft.areas')\nlocal M={}\n"),
        ("""    local o=state.objects[variant]
    if not valid(o) then
""", """    local o=state.objects[variant]
    if areas.on and o and not valid(o) then -- PS3: put away with its area, or not back yet
        if not force and not areas.near(target) then return end
        areas.bring(types.Light,target)
    end
    if not valid(o) then
"""),
    ],
    S + 'crew.lua': [
        ("""    function api.releaseExternal()
""", """    function api.releaseBoat(id) -- PS3: the boat is about to be put somewhere else without them
        for index,m in ipairs(S.members) do
            if m.boat==id then detach(m,index,nil,m.mode=='wait' and 'wait' or 'follow')
            elseif m.boarding and m.boarding.boat==id then m.boarding=nil;state(m,'follow') end
        end
    end
    function api.releaseExternal()
"""),
    ],
    S + 'global.lua': [
        ("local lights=require('scripts.Watercraft.lights')\n", """local lights=require('scripts.Watercraft.lights')
local areas=require('scripts.Watercraft.areas')
local strays=require('scripts.Watercraft.strays').new(function() return fleet end)
"""),
        ("""local function stash()
    if not valid(boat) then return end
""", """local function stash()
    if not valid(boat) then
        -- PS3: put away, not gone. Its last pose says where it lies.
        local slot=areas.on and boat and fleet[cfg.id]
        if slot and slot.boat==boat and lastPose then slot.pose=lastPose end
        return
    end
"""),
        ("""    crew.reconcile()
    for id,slot in pairs(fleet) do
        local model=models.get(id)
""", """    crew.reconcile()
    for id,slot in pairs(fleet) do slot.away=areas.on and slot.placed and not valid(slot.boat) or nil;if not slot.away then
        local model=models.get(id)
"""),
        ("""        fleet[id]=slot
    end
    cfg=models.get(cfg.id)
    local slot=fleet[cfg.id];boat,passenger=slot.boat,slot.passenger;passengerOn=slot.passengerOn
    lastPose=physics.copy(slot.pose);queuedPose=physics.copy(lastPose);queuedPose.forcePlace=riding
    settleFrames=6;epoch=epoch+1;rebind=true
""", """        fleet[id]=slot
    end end
    cfg=models.get(cfg.id)
    local slot=fleet[cfg.id]
    if slot and valid(slot.boat) then
        boat,passenger=slot.boat,slot.passenger;passengerOn=slot.passengerOn
        lastPose=physics.copy(slot.pose);queuedPose=physics.copy(lastPose);queuedPose.forcePlace=riding
        settleFrames=6;epoch=epoch+1;rebind=true
    else -- PS3: the boat used last is put away: nothing to steer until the player is near one
        boat,passenger=slot and slot.boat,nil;passengerOn,riding,coasting=false,false,false
        lastPose=slot and slot.pose and physics.copy(slot.pose);queuedPose=nil;epoch=epoch+1
    end
"""),
        ("""local function discoverCargoBoat(object)
    if not valid(object) or not types.Activator.objectIsInstance(object) then return end
""", """-- PS3: a boat whose area was put away is back. It lies where the area has kept it.
local function arrived(id,slot)
    local q=slot.boat.position
    slot.away=nil;slot.coasting=false;slot.queuedPose=nil
    slot.pose={x=q.x,y=q.y,z=q.z,yaw=heel.yaw(slot.boat),speed=0,vx=0,vy=0,omega=0}
    if id==cfg.id or not valid(boat) then selectBoat(id);rebind=true end
    bindInteractions()
end
local function discoverCargoBoat(object)
    if not valid(object) then return end
    if not types.Activator.objectIsInstance(object) then
        if areas.on and not object.contentFile then strays.active(object) end
        return
    end
"""),
        ("""    for _,slot in pairs(fleet) do if slot.boat==object then return end end
    local instance=models.instance(model.id,object.id)
    local q=object.position
""", """    for id,slot in pairs(fleet) do if slot.boat==object then
        if areas.on and (slot.away or not valid(boat)) then arrived(id,slot) end
        return
    end end
    local instance=models.instance(model.id,object.id)
    local q=object.position
"""),
        ("""    prepareHeel(dt)
    syncCargo()
""", """    prepareHeel(dt)
    syncCargo()
    strays.update()
"""),
        ("""return {
    engineHandlers={onUpdate=function(dt)scanFollowers(dt)""", """-- PS3 (v5.40): "Reset boat positions" in Mod Config. Nothing sends a boat home by itself. This puts every boat of the
-- plugin back where the game has it at the start, with its chests and lanterns. The one the player is on stays.
local docks={{1,-8,3,'canoe'},{2,17,4,'dunmer_gondola'},{3,7,22,'dunmer'},{4,2,-13,'imperial_skiff'}} -- reference, area, profile
local function sendHome(id,slot,p)
    local model,q=models.get(id),slot.boat.position
    crew.releaseBoat(id)
    areas.bring(types.Container,q,512);areas.bring(types.Light,q,512) -- what belongs to the boat comes along
    bridge.stop(slot.boat)
    slot.pose=physics.copy(p);slot.queuedPose=nil;slot.coasting=false;slot.away=nil
    slot.heel,slot.pitch,slot.pitchSpeed,slot.heelPose=0,0,nil,nil
    cargo.sync(slot,model,p,true);cargo.hold(slot)
    lights.sync(slot,model,p,true)
    place(slot.boat,p,p.yaw)
    if id==cfg.id then
        wake.reset();oarRipples.stop();boatSound.reset()
        boat=slot.boat;coasting=false;queuedPose=nil;lastPose=physics.copy(p);settleFrames=6;epoch=epoch+1
        interactionCooldown=core.getSimulationTime()+.3
        player:sendEvent('WTP_Available',{boat=boat,passenger=passenger,epoch=epoch,pose=p,model=cfg.id,passengerCount=crew.count(cfg.id),drifters=drifters()})
    end
end
local function resetBoats()
    if not valid(player) then return end
    local result={moved={},home={},used={},missing={}}
    local outside=player.cell and player.cell.isExterior
    towing:reset();stash()
    for _,dock in ipairs(docks) do
        local object=world.getObjectByFormId(core.getFormId('Watercraft.esp',dock[1]))
        local id,slot
        local function find() for key,entry in pairs(fleet) do if entry.boat==object then id,slot=key,entry end end end
        find()
        if not valid(object) then areas.bring(types.Activator,{x=(dock[2]+.5)*8192,y=(dock[3]+.5)*8192}) end
        if not valid(object) and slot and slot.pose then areas.bring(types.Activator,slot.pose) end
        local list=result.missing
        if valid(object) and object.cell then
            local model=models.get(dock[4])
            local start,forward=object.startingPosition,object.startingRotation*util.vector3(0,1,0)
            local level=world.getExteriorCell(math.floor(start.x/8192),math.floor(start.y/8192)).waterLevel or 0
            local p={x=start.x,y=start.y,z=level+(model.waterOffset or 0),yaw=math.atan2(forward.x,forward.y),speed=0,vx=0,vy=0,omega=0}
            local q=object.position;local here={x=q.x,y=q.y,z=q.z,yaw=heel.yaw(object)}
            if (q.x-p.x)^2+(q.y-p.y)^2<1 and math.abs(math.sin((here.yaw-p.yaw)/2))<.005 then list=result.home
            elseif riding and slot and id==cfg.id or outside and (interaction.onDeck(here,player.position,model) or interaction.onDeck(p,player.position,model)) then list=result.used
            else
                discoverCargoBoat(object);find()
                if slot then sendHome(id,slot,p);strays.search(p);list=result.moved end
            end
        end
        list[#list+1]=models.get(dock[4]).name
    end
    print(string.format('[Watercraft] BOATS_RESET moved=%d home=%d used=%d missing=%d',#result.moved,#result.home,#result.used,#result.missing))
    types.Player.sendMenuEvent(player,'WC_BoatsReset',result)
end
return {
    engineHandlers={onUpdate=function(dt)scanFollowers(dt)"""),
        ("""                if not models.find(id) or (slot.placed and not valid(slot.boat)) then
""", """                -- PS3: a boat far from the player is not gone; its area is put away as soon as the save has been read.
                local away=areas.on and slot.placed and slot.boat and slot.boat.contentFile and not valid(slot.boat)
                if away and id==data.model and data.pose then slot.pose=data.pose end
                if not models.find(id) or (slot.placed and not valid(slot.boat) and not away) then
"""),
        ("""        WCF_Status=crew.followStatus,
""", """        WC_ResetBoats=resetBoats,
        WCF_Status=crew.followStatus,
"""),
    ],
    'l10n/Watercraft/en.yaml': [
        ('BoatMenuTitle: "Boat menu"\n', '''BoatMenuTitle: "Boat menu"
SettingsPage: "Watercraft settings"
ResetHints: "boats reset positions home dock storage chest canoe gondola rowboat skiff"
ResetHelp: "A boat stays where you leave it, in your saves as well. This button puts every boat back at its home dock, with its lanterns, its storage chests and everything in them. A boat that you steer or stand on stays where it is."
ResetDocks: "Canoe: Gnaar Mok\\nDunmer gondola: Sadrith Mora\\nDunmer rowboat: Dagon Fel\\nImperial skiff: Ebonheart"
ResetButton: "Reset boat positions"
ResetNoGame: "Load a saved game first."
ResetWorking: "One moment..."
ResetMoved: "Back at the home dock: {names}."
ResetHome: "Was there already: {names}."
ResetUsed: "Not moved, because you stand on it or in its place: {names}."
ResetMissing: "Not found: {names}."
'''),
    ],
    'l10n/Watercraft/ru.yaml': [
        ('BoatMenuTitle: "Меню лодки"\n', '''BoatMenuTitle: "Меню лодки"
SettingsPage: "Watercraft: настройки"
ResetHints: "лодки вернуть причал сундук каноэ гондола скиф"
ResetHelp: "Лодка остаётся там, где вы её оставили, в том числе в сохранениях. Эта кнопка возвращает все лодки к их причалам вместе со светильниками, сундуками и всем, что в них лежит. Лодка, которой вы управляете или на которой стоите, остаётся на месте."
ResetDocks: "Каноэ: Гнаар Мок\\nДанмерская гондола: Садрит Мора\\nДанмерская гребная лодка: Дагон Фел\\nИмперский скиф: Эбенгард"
ResetButton: "Вернуть лодки к причалам"
ResetNoGame: "Сначала загрузите игру."
ResetWorking: "Минуту..."
ResetMoved: "Снова у причала: {names}."
ResetHome: "Уже были там: {names}."
ResetUsed: "Не перемещено, вы стоите на лодке или на её месте: {names}."
ResetMissing: "Не найдено: {names}."
'''),
    ],
}


def edited(read):
    """{name in the package: new text}; read(name) gives 5.39's text."""
    out = {BASE + name: (HERE / 'new' / name).read_bytes().decode('utf-8') for name in NEW}
    for name, pairs in CHANGES.items():
        text = read(BASE + name)
        crlf = '\r\n' in text
        text = text.replace('\r\n', '\n')
        for old, new in pairs:
            assert text.count(old) == 1, (name, text.count(old), old)
            text = text.replace(old, new)
        out[BASE + name] = text.replace('\n', '\r\n') if crlf else text
    return out


def patch(root):
    root, = [p for p in Path(root).rglob('watercraft') if (p / 'content/scripts').is_dir()]
    base = root / 'content'
    for name, text in edited(lambda n: (base / n[len(BASE):]).read_bytes().decode('utf-8')).items():
        (base / name[len(BASE):]).write_bytes(text.encode('utf-8'))

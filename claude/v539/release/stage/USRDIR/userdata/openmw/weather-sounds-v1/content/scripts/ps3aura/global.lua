-- Claude 2026-12-08 (v4.74): AURA ambience port, global side. The PS3 version of AURA OpenMW 0.9.1's global.lua,
-- door_bleed_controller, static_controller, populated_controller, activation_sound_controller and the actor combat
-- hook. What it does, and what it costs:
-- * Nothing while every option it serves is off: onUpdate returns at once, no handler does any work, no actor gets a
--   script. The options come from the player script (PS3AuraConfig, sent only when they change).
-- * Lists only the player's own cell (object_query.setAllowedCell), once per cell, cached; record text and the
--   pattern matches are cached per record id. AURA re-listed and re-matched cells every 0.5-1 s and loaded each door's
--   destination cell to classify it; here destinations are classified by name, or by what the player found there
--   on an earlier visit (saved with the game).
-- * Door bleed and object loops are positioned native streams (core.ps3Aura slots 8-39, weather.cpp v4.74): no
--   per-door or per-object scripts, no sound buffers. Slots change only when the wanted set changes.
-- * Container and hide-flap sounds use activation handlers (no scripts on containers). The taunt hook is attached
--   only to actors near the player, and only while a taunt option is on; it is removed when they are turned off.
local core = require('openmw.core')
local world = require('openmw.world')
local types = require('openmw.types')
local I = require('openmw.interfaces')

local objectQuery = require('scripts.aura_openmw.core.object_query')
local cellContext = require('scripts.aura_openmw.core.cell_context')
local interiorContext = require('scripts.aura_openmw.core.interior_context')
local trackPicker = require('scripts.aura_openmw.core.track_picker')
local doorData = require('scripts.aura_openmw.indoor.door_bleed_data')
local npcServiceData = require('scripts.aura_openmw.indoor.npc_service_data')
local outdoorsData = require('scripts.aura_openmw.outdoor.outdoors_data')
local populatedData = require('scripts.aura_openmw.outdoor.populated_data')
local staticData = require('scripts.aura_openmw.statics.static_data')
local activationData = require('scripts.aura_openmw.objects.activation_sound_data')
local paths = require('scripts.ps3aura.paths')

local aura = core.ps3Aura -- nil off the PS3 build: positioned loops are then silent
local HIT_SCRIPT = 'scripts/ps3aura/actor_hit.lua'

local DOOR_FIRST, DOOR_LAST = 8, 15
local OBJECT_FIRST, OBJECT_LAST = 16, 39
local POSITIONED_FADE = 1.0
local HYSTERESIS = 150
local MAX_LEARNED = 1024

local cfg = {}
local wx = { weatherState = 'normal', weatherClass = 'clear', rainIntensity = 'medium', timeBucket = 'd', climate = 'gra' }
local learned = {} -- interior cell id -> interior type ('' = none), from visits
local learnedCount = 0

local function lower(value)
    return string.lower(tostring(value or ''))
end

local function cellKey(cell)
    return tostring(cell.id or '') .. ':' .. tostring(cell.name or '')
end

local function anyOn()
    return cfg.doors or cfg.doorsInterior or cfg.banner or cfg.rope or cfg.photo or cfg.rainStatics
        or cfg.populated or cfg.biomeDuck or cfg.interior or cfg.tent or cfg.taunts
end

local function distance2(object, x, y, z)
    local p = object.position
    local dx, dy, dz = p.x - x, p.y - y, p.z - z
    return dx * dx + dy * dy + dz * dz
end

---------------------------------------------------------------------------------------------------------------------
-- Positioned slots: key -> slot, with the last request sent, so a slot is written only when something changed.
local Slots = {}
Slots.__index = Slots

local function newSlots(first, last)
    local self = setmetatable({ first = first, last = last, byKey = {}, free = {} }, Slots)
    for slot = last, first, -1 do
        self.free[#self.free + 1] = slot
    end
    return self
end

function Slots:apply(wanted)
    for key, entry in pairs(self.byKey) do
        if not wanted[key] then
            if aura then
                aura(entry.slot, '', 0, POSITIONED_FADE)
            end
            if cfg.trace then
                print(string.format('AURA_SLOT slot=%d path= vol=0.00', entry.slot))
            end
            self.free[#self.free + 1] = entry.slot
            self.byKey[key] = nil
        end
    end
    for key, want in pairs(wanted) do
        local entry = self.byKey[key]
        if not entry and #self.free > 0 then
            entry = { slot = table.remove(self.free) }
            self.byKey[key] = entry
        end
        if entry and (entry.path ~= want.path or math.abs((entry.volume or -1) - want.volume) > 0.01) then
            entry.path = want.path
            entry.volume = want.volume
            local p = want.position
            if aura then
                aura(entry.slot, want.path, want.volume, POSITIONED_FADE, p.x, p.y, p.z)
            end
            if cfg.trace then
                print(string.format('AURA_SLOT slot=%d path=%s vol=%.2f pos=%.0f,%.0f,%.0f', entry.slot, want.path,
                    want.volume, p.x, p.y, p.z))
            end
        end
    end
end

function Slots:clear()
    self:apply({})
end

function Slots:count()
    local n = 0
    for _ in pairs(self.byKey) do
        n = n + 1
    end
    return n
end

local doorSlots = newSlots(DOOR_FIRST, DOOR_LAST)
local objectSlots = newSlots(OBJECT_FIRST, OBJECT_LAST)

---------------------------------------------------------------------------------------------------------------------
-- Per-cell scans (player's cell only), cached for the last few cells.
local scans = {}
local scanOrder = {}

local function containsAny(text, patterns)
    for _, pattern in ipairs(patterns or {}) do
        if text:find(pattern, 1, true) then
            return pattern
        end
    end
    return nil
end

local staticMatchCache = {} -- record id -> matches table or false
local STATIC_MODULES = { 'rainOnStatics', 'bannerFlap', 'ropeBridge', 'photodragons' }
local lowerModules = {}
for _, name in ipairs(STATIC_MODULES) do
    local module = staticData.modules[name]
    local ids, blocked = {}, {}
    for _, v in ipairs(module.ids or {}) do
        ids[#ids + 1] = lower(v)
    end
    for _, v in ipairs(module.blocked or {}) do
        blocked[#blocked + 1] = lower(v)
    end
    lowerModules[name] = { ids = ids, blocked = blocked }
end

local function staticMatches(object)
    local id = object.recordId
    local hit = id and staticMatchCache[id]
    if hit ~= nil then
        return hit or nil
    end
    local text = objectQuery.scanText(object)
    local matches = false
    for _, name in ipairs(STATIC_MODULES) do
        local module = lowerModules[name]
        if not containsAny(text, module.blocked) and containsAny(text, module.ids) then
            matches = matches or {}
            matches[name] = true
        end
    end
    if id then
        staticMatchCache[id] = matches
    end
    return matches or nil
end

-- AURA lower-cases its patterns at every match; done once here.
local populatedStaticPatterns = {}
for typeName, patterns in pairs(populatedData.staticPatterns or {}) do
    local list = {}
    for _, pattern in ipairs(patterns) do
        list[#list + 1] = lower(pattern)
    end
    populatedStaticPatterns[typeName] = list
end

local RUIN_TYPES = { 'dae', 'dwe' }
local ruinCache = {}

local function ruinType(object)
    local id = object.recordId
    local hit = id and ruinCache[id]
    if hit ~= nil then
        return hit or nil
    end
    local text = objectQuery.scanText(object)
    local found = false
    for _, typeName in ipairs(RUIN_TYPES) do
        if containsAny(text, populatedStaticPatterns[typeName]) then
            found = typeName
            break
        end
        if text:find('ex_', 1, true) then
            if typeName == 'dae' and (text:find('_dae', 1, true) or text:find('dae_', 1, true) or text:find('daed', 1, true)) then
                found = typeName
                break
            end
            if typeName == 'dwe' and (text:find('_dwe', 1, true) or text:find('dwe_', 1, true) or text:find('dwrv', 1, true)
                    or text:find('dwemer', 1, true) or text:find('dwarven', 1, true)) then
                found = typeName
                break
            end
        end
    end
    if id then
        ruinCache[id] = found
    end
    return found or nil
end

local function isRegionName(name)
    name = lower(name)
    return name == '' or name:find(' region', -7, true) ~= nil
end

local function classifyPopulatedByName(cell)
    local text = lower(cell.name) .. ' ' .. lower(cell.id)
    for typeName, patterns in pairs(populatedData.cellNamePatterns or {}) do
        for _, pattern in ipairs(patterns) do
            if text:find(lower(pattern), 1, true) then
                return typeName
            end
        end
    end
    return nil
end

local function classifyPopulatedByStatics(list, minStatics)
    local counts = {}
    for _, object in ipairs(list) do
        local text = objectQuery.scanText(object)
        for typeName, patterns in pairs(populatedStaticPatterns) do
            if containsAny(text, patterns) then
                counts[typeName] = (counts[typeName] or 0) + 1
                if counts[typeName] >= minStatics then
                    return typeName
                end
            end
        end
    end
    local best, bestCount = nil, 0
    for typeName, count in pairs(counts) do
        if count > bestCount then
            best, bestCount = typeName, count
        end
    end
    return best
end

local function remember(cell, interiorType)
    local id = tostring(cell.id or '')
    if id == '' then
        return
    end
    if learned[id] == nil then
        learnedCount = learnedCount + 1
        if learnedCount > MAX_LEARNED then
            learned = {}
            learnedCount = 1
        end
    end
    learned[id] = interiorType or ''
end

-- What the enabled controllers need about the player's cell, built once per cell (options changes clear it).
local function scanCell(cell)
    local key = cellKey(cell)
    objectQuery.setAllowedCell(cell)
    local scan = scans[key]
    if scan then
        return scan
    end
    local outdoor = cellContext.isOutdoorLikeCell(cell)
    scan = { key = key, cell = cell, outdoor = outdoor, statics = {}, ruins = {}, doors = nil }
    local wantStatics = outdoor and (cfg.banner or cfg.rope or cfg.photo or cfg.rainStatics)
    local wantRuins = outdoor and (cfg.populated or cfg.biomeDuck) and cfg.ruins
    if wantStatics or wantRuins then
        for _, object in ipairs(objectQuery.getStaticsAndActivators(cell)) do
            -- Statics never move: positions and slot keys are read once here, so the 1 s polls are plain arithmetic.
            if wantStatics then
                local matches = staticMatches(object)
                if matches then
                    local position = object.position
                    local id = tostring(object.id)
                    local keys = {}
                    for module in pairs(matches) do
                        keys[module] = id .. module
                    end
                    scan.statics[#scan.statics + 1] = { object = object, matches = matches, keys = keys,
                        position = position, x = position.x, y = position.y, z = position.z }
                end
            end
            if wantRuins then
                local ruin = ruinType(object)
                if ruin then
                    local position = object.position
                    scan.ruins[#scan.ruins + 1] = { object = object, type = ruin,
                        x = position.x, y = position.y, z = position.z }
                end
            end
        end
    end
    if outdoor then
        if (cfg.populated or cfg.biomeDuck) and not isRegionName(cell.name) then
            scan.populatedType = classifyPopulatedByName(cell)
                or classifyPopulatedByStatics(objectQuery.getStaticsAndActivators(cell), 3)
        end
    elseif cfg.interior or cfg.doors or cfg.tent or cfg.doorsInterior then
        local summary = npcServiceData.summarize(cell, world.players[1])
        local serviceType, serviceReason = npcServiceData.classify(summary, nil)
        local interiorType = doorData.classifyDetailed(cell, {
            serviceInteriorType = serviceType,
            serviceInteriorReason = serviceReason,
        })
        scan.interiorType = interiorType
        scan.isTent = interiorContext.isTentOrYurtCell(cell)
        remember(cell, interiorType)
    end
    scans[key] = scan
    scanOrder[#scanOrder + 1] = key
    if #scanOrder > 3 then
        scans[table.remove(scanOrder, 1)] = nil
    end
    return scan
end

---------------------------------------------------------------------------------------------------------------------
-- Door bleed.
local function byDistance(a, b)
    return a.d2 < b.d2
end

local function regionClimate(cell)
    local region = cell and cell.region
    if type(region) ~= 'string' then
        region = region and (region.id or region.name)
    end
    local key = lower(region)
    return outdoorsData.regionClimateMap[key] or outdoorsData.regionClimateMap[(key:gsub('%s+region$', ''))]
        or wx.climate or 'gra'
end

local function destinationType(dest)
    local hit = learned[tostring(dest.id or '')]
    if hit ~= nil then
        return hit ~= '' and hit or nil
    end
    return doorData.classify(dest) -- names only: the destination is never listed (object_query gate)
end

local function doorPath(door, mode, cell)
    local dest = objectQuery.getDoorDestinationCell(door)
    if not dest then
        return nil
    end
    local key = tostring(door.id)
    if mode == 'exterior' then
        if cellContext.isOutdoorLikeCell(dest) or interiorContext.isTentOrYurtCellName(dest) then
            return nil
        end
        local tracks = doorData.getTracks(destinationType(dest))
        return tracks and trackPicker.pickStableTrack(tracks, key)
    end
    if not cellContext.isOutdoorLikeCell(dest) then
        return nil
    end
    if wx.weatherClass == 'ashstorm' or wx.weatherClass == 'blight' then
        return nil -- AURA plays the storm's own sound record here; the PS3 port streams only AURA files
    end
    if wx.weatherState == 'rain' and not interiorContext.isTentOrYurtCell(cell) then
        local group = outdoorsData.weatherSoundData.rain
        group = group and group[(wx.weatherClass == 'thunderstorm' or wx.weatherClass == 'storm') and 'Thunderstorm' or 'Rain']
        local path = group and (group[wx.rainIntensity] or group.medium)
        if path then
            return path
        end
    end
    local byTime = outdoorsData.soundData.outdoor[regionClimate(dest)]
    local tracks = byTime and byTime[wx.timeBucket == 'n' and 'n' or 'd']
    return tracks and trackPicker.pickStableTrack(tracks, tostring(dest.id or dest.name))
end

local function updateDoors(scan, p)
    local mode = scan.outdoor and 'exterior' or 'interior'
    local on = (mode == 'exterior' and cfg.doors) or (mode == 'interior' and cfg.doorsInterior)
    if not on or (mode == 'interior' and scan.isTent) then
        doorSlots:clear()
        return
    end
    -- Exit-door paths depend on the weather and the hour: rebuilt when those change. Exterior doors play the
    -- room behind them, so their list is built once per cell.
    local wxKey = mode == 'exterior' and 'exterior'
        or (wx.weatherState .. wx.weatherClass .. wx.rainIntensity .. wx.timeBucket)
    if not scan.doors or scan.doorsKey ~= wxKey then
        scan.doorsKey = wxKey
        scan.doors = {}
        for _, door in ipairs(objectQuery.getDoors(scan.cell)) do
            if objectQuery.isTeleportDoor(door) then
                local path = paths.ps3(doorPath(door, mode, scan.cell))
                if path then
                    local position = door.position
                    scan.doors[#scan.doors + 1] = { object = door, path = path, key = tostring(door.id),
                        position = position, x = position.x, y = position.y, z = position.z }
                end
            end
        end
    end
    local volume = (mode == 'exterior' and cfg.extDoorVolume or cfg.intDoorVolume) * cfg.master
    local start = cfg.doorStart or 1000
    local near, far = start * start, (start + HYSTERESIS) * (start + HYSTERESIS)
    local px, py, pz = p.x, p.y, p.z
    local picks = nil
    for _, entry in ipairs(scan.doors) do
        local dx, dy, dz = entry.x - px, entry.y - py, entry.z - pz
        local d2 = dx * dx + dy * dy + dz * dz
        if d2 <= near or (d2 <= far and doorSlots.byKey[entry.key]) then
            picks = picks or {}
            picks[#picks + 1] = { entry = entry, d2 = d2 }
        end
    end
    local wanted = {}
    if picks then
        table.sort(picks, byDistance)
        local count, max = 0, cfg.doorMax or 2
        for _, pick in ipairs(picks) do
            local entry = pick.entry
            if entry.object:isValid() then
                wanted[entry.key] = { path = entry.path, volume = volume, position = entry.position }
                count = count + 1
                if count >= max then
                    break
                end
            end
        end
    end
    doorSlots:apply(wanted)
end

---------------------------------------------------------------------------------------------------------------------
-- Object loops: banners, rope bridges, photodragons, rain on fabric.
local MODULE_START = { rainOnStatics = 1000, bannerFlap = 1000, ropeBridge = 2000, photodragons = 1000 }
local MODULE_NEAR, MODULE_FAR = {}, {}
for module, start in pairs(MODULE_START) do
    MODULE_NEAR[module] = start * start
    MODULE_FAR[module] = (start + HYSTERESIS) * (start + HYSTERESIS)
end
local OBJECT_REACH = (2000 + HYSTERESIS) * (2000 + HYSTERESIS) -- nothing plays farther away

local function consider(picks, entry, module, path, volume, d2)
    local key = entry.keys[module]
    if d2 <= MODULE_NEAR[module] or (d2 <= MODULE_FAR[module] and objectSlots.byKey[key]) then
        picks = picks or {}
        picks[#picks + 1] = { key = key, d2 = d2, path = path, volume = volume, position = entry.position,
            object = entry.object }
    end
    return picks
end

local function updateObjects(scan, p)
    if not scan.outdoor or not (cfg.banner or cfg.rope or cfg.photo or cfg.rainStatics) then
        objectSlots:clear()
        return
    end
    local strongWind = wx.weatherState == 'rain' or wx.weatherState == 'ashstorm' or wx.weatherState == 'snow'
    local useRain = cfg.rainStatics and wx.weatherState == 'rain'
    local useBanner, useRope, usePhoto = cfg.banner, cfg.rope, cfg.photo
    local sp = staticData.soundPaths
    local banner = paths.ps3(strongWind and sp.bannerStrong or sp.bannerLight)
    local rain = paths.ps3(sp.rainOnStatics[wx.rainIntensity] or sp.rainOnStatics.medium)
    local rope = paths.ps3(sp.ropeBridge)
    local photo = paths.ps3(sp.photodragons)
    local master = cfg.master
    local px, py, pz = p.x, p.y, p.z
    local picks = nil
    for _, entry in ipairs(scan.statics) do
        local dx, dy, dz = entry.x - px, entry.y - py, entry.z - pz
        local d2 = dx * dx + dy * dy + dz * dz
        if d2 <= OBJECT_REACH then
            local m = entry.matches
            if useRain and m.rainOnStatics then
                picks = consider(picks, entry, 'rainOnStatics', rain, cfg.rainStaticsVolume * master, d2)
            end
            if useBanner and m.bannerFlap then
                picks = consider(picks, entry, 'bannerFlap', banner, cfg.bannerVolume * master, d2)
            end
            if useRope and m.ropeBridge then
                picks = consider(picks, entry, 'ropeBridge', rope, cfg.ropeVolume * master, d2)
            end
            if usePhoto and m.photodragons then
                picks = consider(picks, entry, 'photodragons', photo, cfg.photoVolume * master, d2)
            end
        end
    end
    local wanted = {}
    if picks then
        table.sort(picks, byDistance)
        local count, max = 0, cfg.objectMax or 3
        for _, pick in ipairs(picks) do
            if pick.object:isValid() then
                wanted[pick.key] = pick
                count = count + 1
                if count >= max then
                    break
                end
            end
        end
    end
    objectSlots:apply(wanted)
end

---------------------------------------------------------------------------------------------------------------------
-- Settlement bed state for the player (slot 1 is the player's): the classification, the NPC count, ruins nearby.
local lastPopulated = nil

local function updatePopulated(scan, player)
    local path, qualified = nil, false
    if (cfg.populated or cfg.biomeDuck) and scan.outdoor and wx.weatherClass ~= 'ashstorm'
        and wx.weatherClass ~= 'blight' then
        local cellType = scan.populatedType
        if not cellType and cfg.ruins then
            local p = player.position
            local px, py, pz = p.x, p.y, p.z
            local limit = 2000 * 2000
            local best, bestD2 = nil, math.huge
            for _, ruin in ipairs(scan.ruins) do
                local dx, dy, dz = ruin.x - px, ruin.y - py, ruin.z - pz
                local d2 = dx * dx + dy * dy + dz * dz
                if d2 <= limit and d2 < bestD2 then
                    best, bestD2 = ruin.type, d2
                end
            end
            cellType = best
        end
        if cellType then
            qualified = true
            local required = (cellType == 'dae' or cellType == 'dwe') and 0 or (cfg.minNpcs or 3)
            local enough = required <= 0
            if not enough and cfg.populated then -- the count matters only for the town bed itself
                local count = 0
                for _, npc in ipairs(objectQuery.getNPCs(scan.cell)) do
                    if npc.enabled ~= false and not types.Actor.isDead(npc) then
                        count = count + 1
                        if count >= required then
                            enough = true
                            break
                        end
                    end
                end
            end
            if enough and cfg.populated then
                local trackType = (wx.timeBucket == 'n' and cellType ~= 'dae' and cellType ~= 'dwe') and 'n' or cellType
                local tracks = populatedData.tracks[trackType]
                local stableKey = (cellType == 'dae' or cellType == 'dwe') and 'ruin-proximity:' or scan.key
                path = tracks and paths.ps3(trackPicker.pickStableTrack(tracks, stableKey))
            end
        end
    end
    local key = tostring(path) .. (qualified and '1' or '0')
    if key ~= lastPopulated then
        lastPopulated = key
        player:sendEvent('PS3AuraPopulated', { path = path, qualified = qualified })
    end
end

---------------------------------------------------------------------------------------------------------------------
-- Taunt hook on nearby actors, only while a taunt option is on.
local hooked = {}
local hookedAny = false
local hookedCount = 0
local MAX_HOOKED = 256

local function updateTauntHooks(player)
    if not cfg.taunts then
        if hookedAny then
            for _, actor in pairs(hooked) do
                if actor:isValid() and actor:hasScript(HIT_SCRIPT) then
                    actor:removeScript(HIT_SCRIPT)
                end
            end
            hooked = {}
            hookedAny = false
            hookedCount = 0
        end
        return
    end
    if hookedCount > MAX_HOOKED then
        local kept, count = {}, 0
        for id, actor in pairs(hooked) do
            if actor:isValid() and actor.cell then
                kept[id] = actor
                count = count + 1
            end
        end
        hooked, hookedCount = kept, count
    end
    local p = player.position
    for _, actor in ipairs(world.activeActors) do
        local id = actor.id
        local known = hooked[id]
        -- Claude 2026-12-22 (v5.39): somebody whose cell was put away and came back has lost the script.
        if (not known or not actor:hasScript(HIT_SCRIPT)) and actor ~= player and distance2(actor, p.x, p.y, p.z) <= 9000000 then
            if not actor:hasScript(HIT_SCRIPT) then
                actor:addScript(HIT_SCRIPT)
            end
            hooked[id] = actor
            hookedAny = true
            if not known then
                hookedCount = hookedCount + 1
            end
        end
    end
end

---------------------------------------------------------------------------------------------------------------------
local lastCellKey = nil
local nextPoll = 0
local evalDirty = true
local evalX, evalY, evalZ = 0, 0, 0
local EVAL_MOVE2 = 48 * 48
local nextNpcPoll = 0
local nextHookPoll = 0

local function sendCell(player, scan)
    player:sendEvent('PS3AuraCell', {
        key = scan.key,
        outdoor = scan.outdoor,
        interiorType = scan.interiorType,
        isTent = scan.isTent == true,
    })
end

local function stopAll()
    doorSlots:clear()
    objectSlots:clear()
    lastPopulated = nil
end

local function update()
    if not anyOn() then
        if lastCellKey then
            stopAll()
            lastCellKey = nil
        end
        if hookedAny then
            updateTauntHooks(nil)
        end
        return
    end
    local now = core.getRealTime()
    if now < nextPoll then
        return
    end
    nextPoll = now + 1.0
    local player = world.players[1]
    local cell = player and player.cell
    if not cell then
        return
    end
    local scan = scanCell(cell)
    if scan.key ~= lastCellKey then
        lastCellKey = scan.key
        evalDirty = true
        nextNpcPoll = 0
        sendCell(player, scan)
    end
    local p = player.position
    local dx, dy, dz = p.x - evalX, p.y - evalY, p.z - evalZ
    if evalDirty or dx * dx + dy * dy + dz * dz >= EVAL_MOVE2 then
        evalDirty = false
        evalX, evalY, evalZ = p.x, p.y, p.z
        updateDoors(scan, p)
        updateObjects(scan, p)
    end
    if now >= nextNpcPoll then
        nextNpcPoll = now + 3.0
        updatePopulated(scan, player)
    end
    if now >= nextHookPoll then
        nextHookPoll = now + 2.0
        updateTauntHooks(player)
    end
end

---------------------------------------------------------------------------------------------------------------------
-- Activation sounds.
local containerKeyCache = {}
local doorMatchCache = {}
local flapCooldownUntil = 0

local function isPlayer(actor)
    return actor and types.Player.objectIsInstance(actor)
end

local function containerKey(object)
    local id = object.recordId
    local hit = id and containerKeyCache[id]
    if hit ~= nil then
        return hit or nil
    end
    local match = activationData.matchContainer(objectQuery.scanText(object))
    local key = match and (match.soundKey or match.category) or false
    if key and not activationData.containerOpenSoundPaths[key] then
        key = false
    end
    if id then
        containerKeyCache[id] = key
    end
    return key or nil
end

local function onContainer(object, actor)
    if not (cfg.containerOpen or cfg.containerClose) or not isPlayer(actor) then
        return
    end
    if types.Lockable.isLocked(object) then
        return
    end
    local key = containerKey(object)
    if not key then
        return
    end
    if cfg.containerOpen then
        local path = paths.ps3(activationData.containerOpenSoundPaths[key])
        if path then
            core.sound.playSoundFile3d(path, object, { volume = cfg.containerOpenVolume * cfg.master })
            if cfg.trace then
                print(string.format('AURA_SHORT path=%s vol=%.2f', path, cfg.containerOpenVolume * cfg.master))
            end
        end
    end
    if cfg.containerClose then
        actor:sendEvent('PS3AuraContainerOpened', { key = key })
    end
end

local function onDoor(object, actor)
    if not cfg.yurt or not isPlayer(actor) then
        return
    end
    local id = object.recordId
    local kind = id and doorMatchCache[id]
    if kind == nil then
        local text = objectQuery.scanText(object)
        local match = activationData.matchDoor(text)
        kind = false
        if match and match.category == 'hidePeltDoor' then
            kind = (text:find('pelt', 1, true) or text:find('bearskin', 1, true) or text:find('fur', 1, true)
                or text:find('hide', 1, true)) and 'pelt' or 'yurt'
        end
        if id then
            doorMatchCache[id] = kind
        end
    end
    if not kind then
        return
    end
    local now = core.getRealTime()
    if now < flapCooldownUntil then
        return
    end
    flapCooldownUntil = now + 1.25
    if cfg.trace then
        print(string.format('AURA_SHORT path=%s kind=%s', paths.ps3(activationData.yurtFlapSoundPath), kind))
    end
    core.sound.playSoundFile3d(paths.ps3(activationData.yurtFlapSoundPath), actor, {
        volume = cfg.yurtVolume * cfg.master,
        pitch = kind == 'pelt' and 0.5 or 0.8,
    })
end

if I.Activation and I.Activation.addHandlerForType then
    I.Activation.addHandlerForType(types.Container, onContainer)
    I.Activation.addHandlerForType(types.Door, onDoor)
end

local function onConfig(data)
    local wasOn = anyOn()
    cfg = data or {}
    -- Scans hold only what the enabled systems needed: start again (the object lists stay cached).
    scans = {}
    scanOrder = {}
    lastPopulated = nil
    lastCellKey = nil
    nextPoll = 0
    evalDirty = true
    if wasOn ~= anyOn() then
        print(string.format('[PS3Aura] global systems %s', anyOn() and 'on' or 'off'))
    end
end

local function onWorld(data)
    local before = wx.weatherState .. wx.weatherClass .. wx.rainIntensity .. wx.timeBucket
    for k, v in pairs(data or {}) do
        wx[k] = v
    end
    if before ~= wx.weatherState .. wx.weatherClass .. wx.rainIntensity .. wx.timeBucket then
        nextPoll = 0
        nextNpcPoll = 0
        evalDirty = true
    end
end

local function onCellQuery()
    lastCellKey = nil
    nextPoll = 0
end

return {
    engineHandlers = {
        onUpdate = update,
        onSave = function()
            return { learned = learned }
        end,
        onLoad = function(saved)
            learned = (saved and saved.learned) or {}
            learnedCount = 0
            for _ in pairs(learned) do
                learnedCount = learnedCount + 1
            end
        end,
    },
    eventHandlers = {
        PS3AuraConfig = onConfig,
        PS3AuraWorld = onWorld,
        PS3AuraCellQuery = onCellQuery,
    },
}

local self = require('openmw.self')
local types = require('openmw.types')
local camera = require('openmw.camera')

local elapsed = 0
local drawn = false
local reported = false

return {
    engineHandlers = {
        onUpdate = function(dt)
            if math.abs(self.position.x + 11300) > 2 or math.abs(self.position.y + 70950) > 2 then
                return
            end
            elapsed = elapsed + dt
            camera.setMode(camera.MODE.FirstPerson)
            camera.setYaw(0)
            camera.setPitch(0)
            if elapsed >= 3 and not drawn then
                types.Actor.setStance(self, types.Actor.STANCE.Weapon)
                drawn = true
                print('WP1332_REFERENCE_DRAW requested=1 elapsed=' .. tostring(elapsed))
            end
            if elapsed >= 5 and not reported then
                local weapon = types.Actor.getEquipment(self)[types.Actor.EQUIPMENT_SLOT.CarriedRight]
                print('WP1332_REFERENCE_READY stance=' .. tostring(types.Actor.getStance(self))
                    .. ' weapon=' .. (weapon and weapon.recordId or 'none')
                    .. ' race=' .. types.NPC.record(self).race
                    .. ' position=' .. tostring(self.position))
                reported = true
            end
        end,
    },
}

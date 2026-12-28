"""crew-player.lua of 5.35 -> 5.36: landing places for companions without a navigation mesh.

The PS3 settings have [Navigator] enable = false, so nearby.findPath answers NavMeshNotFound for every place and the
mod's assisted landing (for a companion who cannot step ashore by himself) never found one. Where there is no mesh at
all, the checks before the path check decide (a floor that is not steep, room to stand, nobody there, not on a boat),
and for places near the player a clear line to the player as well. With a mesh nothing changes."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from edits import Edit

e = Edit('watercraft/content/scripts/Watercraft/crew-player.lua')
e.once('''local function onBoat(p,only,strict)
''', '''-- 5.36: no navigation mesh on the PS3 ([Navigator] enable = false). Where there is none, the floor and the room to
-- stand (checked before) and a clear line to the player decide.
local function reachable(status,from,to)
    if status~=nearby.FIND_PATH_STATUS.NavMeshNotFound then return status==nearby.FIND_PATH_STATUS.Success end
    local up=util.vector3(0,0,64)
    return not from or not nearby.castRay(from+up,to+up,{collisionType=mask}).hit
end
local function onBoat(p,only,strict)
''')
e.once('''        if status==nearby.FIND_PATH_STATUS.Success then result[#result+1]=q end
    end
    -- Scan the full nearby ring''', '''        if reachable(status) then result[#result+1]=q end
    end
    -- Scan the full nearby ring''')
e.once('''                        if status==nearby.FIND_PATH_STATUS.Success then result[#result+1]=q end
''', '''                        if reachable(status,q,p) then result[#result+1]=q end
''')
e.save()

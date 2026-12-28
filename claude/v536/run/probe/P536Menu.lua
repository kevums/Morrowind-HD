-- Emulator test copies only, never in a package. Saves, loads and removes one save of its own.
local menu=require('openmw.menu')
local NAME='P536 test'
local function find()
    local dir=menu.getCurrentSaveDir()
    for slot,save in pairs(dir and menu.getSaves(dir) or {}) do if save.description==NAME then return dir,slot end end
end
return {eventHandlers={
    P536_Save=function() menu.saveGame(NAME);local dir,slot=find();print('[P536] SAVED '..tostring(dir)..' '..tostring(slot)) end,
    P536_Load=function() local dir,slot=find();print('[P536] LOAD '..tostring(dir)..' '..tostring(slot));if slot then menu.loadGame(dir,slot) end end,
    P536_Forget=function()
        local dir,slot=find();local n=0
        while slot and n<9 do menu.deleteGame(dir,slot);n=n+1;dir,slot=find() end
        print('[P536] FORGOTTEN '..n)
    end,
}}

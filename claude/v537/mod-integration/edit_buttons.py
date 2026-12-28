"""Expanded inventory, 5.36 -> 5.37: the buttons of the game's own menus, and sharing with companions.
python -B claude/v537/mods/edit_buttons.py

ps3buttons.lua (new)  What each button does in each window, one table for the actions and the bar at the bottom.
ps3.lua               The engine's new signals; the D-pad's selection against the wand's trembling pointer; the
                      companion's window (made on demand by the port), or the game's own two windows without it.
inventory.lua         Asks the table first. A move may say whether it carries the item or hands it over.
mode.lua, companion.lua   The strip's buttons can be pressed by a button of the pad. Close at a companion leaves as
                      Circle does, with the game's warning when the companion would lose by the trade.
item_stack_modal.lua  Cross and Circle answer the count prompt.
toolkit.lua, item_list.lua, item_grid.lua, window_manager.lua, draganddrop.lua   Where those signals are used.
tooltips/player.lua   The description beside the row that the D-pad has selected.
settings, texts       The switch back to the 5.36 buttons, and what the three changeable buttons do now.
"""
from pathlib import Path

import make537
from edit537 import MODS, Edit

KIT = 'inventory-redone/content/scripts/uitoolkit/'
MOD = 'inventory-redone/content/scripts/inventoryextenderredone/'
TEXTS = 'inventory-redone/content/l10n/inventoryextenderredone/'

# --- the table ----------------------------------------------------------------------------------------------------------
new = Path(__file__).resolve().parent / 'new/ps3buttons.lua'
make537.note(MODS + MOD + 'ps3buttons.lua')
target = make537.FILES / (MODS + MOD + 'ps3buttons.lua')
target.parent.mkdir(parents=True, exist_ok=True)
target.write_bytes(new.read_bytes().replace(b'\r\n', b'\n'))

# --- signals of the engine ----------------------------------------------------------------------------------------------
f = Edit(MOD + 'ps3.lua')
f.once('''local core = require('openmw.core')
local D =''', '''local core = require('openmw.core')
local ui = require('openmw.ui')
local D =''')
f.once('''function M.cursorMoved() return read() % 32 >= 16 end
''', '''function M.cursorMoved() return read() % 32 >= 16 end
-- A box of the game itself, or the console, lies over the scripts' windows: their buttons are not meant.
function M.covered() return read() % 64 >= 32 end
-- The click under way comes from T or the Move button of a wand, not from Cross.
function M.wandTrigger()
    local bits = read()
    return bits % 4 ~= 0 and bits % 8 < 4
end

-- The wand's Square, Triangle and Select come from the engine; should the console list the wand as a pad as well, a press
-- could come twice. Nobody presses one of them twice within an eighth of a second.
local TWICE = { [input.CONTROLLER_BUTTON.X] = true, [input.CONTROLLER_BUTTON.Y] = true, [input.CONTROLLER_BUTTON.Back] = true }
local lastButton, lastTime
function M.echo(button)
    if not TWICE[button] or M.profile() == 0 then return false end
    local now = core.getRealTime()
    if button == lastButton and now - lastTime < 0.125 then return true end
    lastButton, lastTime = button, now
    return false
end

-- What the D-pad has selected stays selected until the pointer moves on purpose: 24 units within 0.4 seconds. Nobody
-- holds a wand quite still, and the row under its pointer took the selection back at once. `shared` is
-- I.UIToolkit.getCtx(): every script has its own copy of this file.
function M.hold(shared, list)
    if shared.ps3Layout then shared.ps3Hold = { list = list } end
end

function M.holding(shared, position)
    local hold = shared.ps3Hold
    if not hold then return false end
    if hold.list:isDestroyed() then
        shared.ps3Hold = nil
        return false
    end
    if position then
        local now = core.getRealTime()
        if hold.from and (position - hold.from):length() > 24 then
            shared.ps3Hold = nil
            return false
        end
        if not hold.from or now - hold.since > 0.4 then hold.from, hold.since = position, now end
    end
    return true
end

-- A click while the D-pad has the selection means that item, wherever the pointer is. An item in the hand is put down
-- at the pointer as always.
function M.heldClick(shared)
    if shared.ps3Carrying or not M.holding(shared) then return false end
    shared.ps3Hold.list:ps3Click()
    return true
end
''')
f.once('''function M.bind(interfaces, api)
    local pending, opened = false, false
    local gamepad = interfaces.GamepadControls
    claim()
''', '''-- openPointer: asked when a window opens, whether the pointer is on.
function M.bind(interfaces, api, openPointer)
    local pending, opened = false, false
    local gamepad = interfaces.GamepadControls
    claim()
    -- The file config/companion-window-original keeps the companion's window the game's own. An item cannot be carried
    -- from one kind of window to the other, so the player's side is the game's own there as well.
    local sharing = M.supports(interfaces, D.Roles.Companion)
    local native = false
''')
f.once('''        if visible then
            gamepad.setGamepadCursorActive(true)
''', '''        if visible then
            gamepad.setGamepadCursorActive(openPointer())
''')
f.once('''                pending = true
                sync()
            else
                gamepad.setGamepadCursorActive(true)
                api.show(role, arg)
            end
        end
        local function hide(arg)
''', '''                pending = true
                sync()
            elseif role == D.Roles.Inventory and not sharing and interfaces.UI.getMode() == D.Modes.Companion then
                native = true
                ui._setWindowDisabled(role, false)
            else
                gamepad.setGamepadCursorActive(openPointer())
                api.show(role, arg)
            end
        end
        local function hide(arg)
            if role == D.Roles.Inventory and native then
                native = false
                ui._setWindowDisabled(role, true)
                return
            end
''')
f.once('''                opened = false
            end
            api.hide(role, arg)
        end
''', '''                opened = false
            end
            api.hide(role, arg)
            -- as the windows before 5.37 left it for whatever comes next
            if interfaces.UI.getMode() == nil then gamepad.setGamepadCursorActive(true) end
        end
''')
f.save()

f = Edit(MOD + 'player.lua')
f.once('''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local syncPS3
''', '''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local Buttons = require('scripts.InventoryExtenderRedone.ps3buttons')
local syncPS3
local bindsChanged = false
configPlayer.onUpdate(function() bindsChanged = true end)
''')
f.once('''        syncPS3 = PS3.bind(I, API)
''', '''        Buttons.syncBinds()
        syncPS3 = PS3.bind(I, API, Buttons.opened)
''')
f.once('''            if syncPS3 then syncPS3() end
''', '''            if bindsChanged then
                bindsChanged = false
                Buttons.syncBinds()
            end
            if syncPS3 then syncPS3() end
''')
f.save()

# --- the window ---------------------------------------------------------------------------------------------------------
f = Edit(MOD + 'toolkit/inventory.lua')
f.once('''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
''', '''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local Buttons = require('scripts.InventoryExtenderRedone.ps3buttons')
''')
f.once('''    self.ps3Favorite = false
    self.arg = data
''', '''    self.ps3Favorite = false
    self.ps3Strip = {} -- what the buttons of the strip do, for the pad: filled in mode.lua and modes/companion.lua
    self.arg = data
''')
f.once('''            ---@cast row InventoryExtenderRedone.RowData
            if PS3.ready then
''', '''            ---@cast row InventoryExtenderRedone.RowData
            if Buttons.on() then return Buttons.onClick(self, row) end
            if PS3.ready then
''')
f.once('''    local binds = configPlayer.keybinds
    if PS3.ready then
''', '''    local binds = configPlayer.keybinds
    if Buttons.on() then
        self.wnd:setControllerHints(Buttons.hints(self))
        return
    end
    if PS3.ready then
''')
f.once('''function Inventory:onKeyboardButtonPress(key)
    self.input(cfgUtil.findMatchingKeyboard(key, configPlayer.keybinds), false)
end
''', '''function Inventory:onKeyboardButtonPress(key)
    local bind = cfgUtil.findMatchingKeyboard(key, configPlayer.keybinds)
    if Buttons.on() and Buttons.onBind(self, bind) then return end
    self.input(bind, false)
end
''')
f.once('''function Inventory:onControllerButtonPress(button)
''', '''function Inventory:onControllerButtonPress(button)
    if Buttons.on() then return Buttons.onPress(self, button) end
''')
f.once('''---@param forceBarterAction boolean? set when delegated from the use action; keeps the delegation one-way
function Inventory:onRowPickup(row, fromKBMKeybind, forceBarterAction)
''', '''---@param forceBarterAction boolean? set when delegated from the use action; keeps the delegation one-way
---@param how string? PS3: 'carry' takes the item in the hand, 'transfer' hands it over; nil decides by the held keys
function Inventory:onRowPickup(row, fromKBMKeybind, forceBarterAction, how)
''')
f.once('''    local transfer = input.isAltPressed() or self.mode == D.Modes.Barter or LT or RT
''', '''    local transfer = how == 'transfer' or how ~= 'carry'
        and (input.isAltPressed() or self.mode == D.Modes.Barter or LT or RT)
''')
f.once('''            itemName = row.itemRecord.name,
''', '''            title = Buttons.on() and Buttons.promptTitle(self) or nil,
            itemName = row.itemRecord.name,
''')
f.save()

# --- the strip ----------------------------------------------------------------------------------------------------------
f = Edit(MOD + 'toolkit/mode.lua')
f.once('''                tooltip = function()
                    if configPlayer.keybinds.b_SwapUsePickup then
''', '''                tooltip = function()
                    if Buttons.on() then
                        return handler.mode == D.Modes.Interface and l10n('UI_Tooltip_UseButton_Swapped') or nil
                    end
                    if configPlayer.keybinds.b_SwapUsePickup then
''')
f.once('''            local btnTakeAll = Components.textButton {
                name = 'takeAll',
                style = theme.IntRe and 'empty' or 'thin',
                text = constants.Strings.TAKE_ALL,
                onClick = function()
                    local mode = handler.mode
                    if mode ~= D.Modes.Container and mode ~= D.Modes.Pickpocket then return end
                    if not ctx.windowArgs[D.Roles.Container] then return end
                    local visibleOnly = input.isShiftPressed()
                    local items = nil

                    if visibleOnly then
                        local visibleItems = handler.table.filteredItems
                        items = {}
                        for i = 1, #visibleItems do
                            local row = visibleItems[i]
                            if row and row.item then
                                items[#items + 1] = row.item
                            end
                        end
                    end

                    if not items or #items > 0 then
                        ctx.dragAndDrop:moveAll(handler.target, omwself, items)
                    end

                    if not visibleOnly then
                        I.UI.removeMode(D.Modes.Container)
                    end
                end,
''', '''            local function takeAll(visibleOnly)
                local mode = handler.mode
                if mode ~= D.Modes.Container and mode ~= D.Modes.Pickpocket then return end
                if not ctx.windowArgs[D.Roles.Container] then return end
                local items = nil

                if visibleOnly then
                    local visibleItems = handler.table.filteredItems
                    items = {}
                    for i = 1, #visibleItems do
                        local row = visibleItems[i]
                        if row and row.item then
                            items[#items + 1] = row.item
                        end
                    end
                end

                if not items or #items > 0 then
                    ctx.dragAndDrop:moveAll(handler.target, omwself, items)
                end

                if not visibleOnly then
                    I.UI.removeMode(D.Modes.Container)
                end
            end
            handler.ps3Strip.takeAll = takeAll
            local btnTakeAll = Components.textButton {
                name = 'takeAll',
                style = theme.IntRe and 'empty' or 'thin',
                text = constants.Strings.TAKE_ALL,
                onClick = function() takeAll(input.isShiftPressed()) end,
''')
f.once('''            local btnPutAll = Components.textButton {
                name = 'putAll',
                style = theme.IntRe and 'empty' or 'thin',
                text = l10n('UI_Text_PutAllButton'),
                onClick = function()
                    local mode = handler.mode
                    if mode ~= D.Modes.Container then return end
                    if not handler.arg then return end
                    local items = {}

                    local visibleItems = handler.table.filteredItems
                    local overrides = ctx.overrides.equipped
                    for i = 1, #visibleItems do
                        local row = visibleItems[i]
                        local item = row and row.item
                        if item and not isFavorite(item) and not helpers.isItemEquipped(item, omwself, overrides)
                        then
                            items[#items + 1] = item
                        end
                    end

                    if not items or #items > 0 then
                        ctx.dragAndDrop:moveAll(omwself, handler.arg, items)
                    end
                end,
''', '''            local function putAll()
                local mode = handler.mode
                if mode ~= D.Modes.Container then return end
                if not handler.arg then return end
                local items = {}

                local visibleItems = handler.table.filteredItems
                local overrides = ctx.overrides.equipped
                for i = 1, #visibleItems do
                    local row = visibleItems[i]
                    local item = row and row.item
                    if item and not isFavorite(item) and not helpers.isItemEquipped(item, omwself, overrides)
                    then
                        items[#items + 1] = item
                    end
                end

                if not items or #items > 0 then
                    ctx.dragAndDrop:moveAll(omwself, handler.arg, items)
                end
            end
            handler.ps3Strip.putAll = putAll
            local btnPutAll = Components.textButton {
                name = 'putAll',
                style = theme.IntRe and 'empty' or 'thin',
                text = l10n('UI_Text_PutAllButton'),
                onClick = putAll,
''')
f.once('''                onClick = function()
                    I.UI.removeMode(handler.role)
                end,
''', '''                onClick = function()
                    -- PS3: as Circle does, so the game can warn that the companion would lose by the trade
                    if PS3.ready and handler.role == D.Roles.Companion then return Buttons.leave(handler) end
                    I.UI.removeMode(handler.role)
                end,
''')
f.once('''local L                 = require('scripts.InventoryExtenderRedone.util.logger').get 'Mode'
''', '''local L                 = require('scripts.InventoryExtenderRedone.util.logger').get 'Mode'
local PS3               = require('scripts.InventoryExtenderRedone.ps3')
local Buttons           = require('scripts.InventoryExtenderRedone.ps3buttons')
''')
f.save()

f = Edit(MOD + 'toolkit/modes/companion.lua')
f.once('''        buttons = { { text = C.Strings.CLOSE } },
    }
''', '''        buttons = { { text = C.Strings.CLOSE } },
        controllerHints = { { text = C.Strings.CLOSE, input = { id = input.CONTROLLER_BUTTON.B } } },
    }
''')
f.once('''local ui    = require 'openmw.ui'
''', '''local ui    = require 'openmw.ui'
local input = require 'openmw.input'
''')
f.once('''                        local theme = Toolkit.getTheme()
                        local btn = Components.textButton {
                            name = 'stats',
                            style = theme.IntRe and 'empty' or 'thin',
                            text = C.Strings.STATS,
                            onClick = function()
                                showStatsPopup(handler.arg)
                            end,
''', '''                        local theme = Toolkit.getTheme()
                        local function stats() showStatsPopup(handler.arg) end
                        handler.ps3Strip.stats = stats
                        local btn = Components.textButton {
                            name = 'stats',
                            style = theme.IntRe and 'empty' or 'thin',
                            text = C.Strings.STATS,
                            onClick = stats,
''')
f.save()

# --- the count prompt ---------------------------------------------------------------------------------------------------
f = Edit(MOD + 'toolkit/item_stack_modal.lua')
f.once('''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
''', '''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local Buttons = require('scripts.InventoryExtenderRedone.ps3buttons')
''')
f.once('''    local closePopup
    local function onButton(button)
        if button == BUTTON.Y then
''', '''    local closePopup
    local function onButton(button)
        if button == BUTTON.A then
            -- with the pointer on, the engine clicks at it: on OK, on Cancel, on the slider
            if not Buttons.on() or I.GamepadControls.isGamepadCursorActive() then return end
            onConfirm(selectedCount)
            closePopup()
        elseif button == BUTTON.Y then
''')
f.once('''    local function onKey(key)
''', '''    -- A button that is still held must not answer the prompt it has just opened.
    local function onHeld(button)
        if not Buttons.on() or button == BUTTON.DPadLeft or button == BUTTON.DPadRight then onButton(button) end
    end
    local function onKey(key)
''')
f.once('''        title = constants.Strings.TAKE,
''', '''        title = opts.title or constants.Strings.TAKE,
''')
f.once('''        onControllerButtonRepeat = onButton,
''', '''        onControllerButtonRepeat = onHeld,
''')
f.once('''        controllerHints = PS3.profile() ~= 0 and PS3.stackHints() or {
''', '''        controllerHints = Buttons.on() and Buttons.promptHints() or PS3.profile() ~= 0 and PS3.stackHints() or {
''')
f.save()

# --- every frame, start sides -------------------------------------------------------------------------------------------
f = Edit(MOD + 'ui/windowmanager.lua')
f.once('''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local WindowManager = {}
''', '''local PS3 = require('scripts.InventoryExtenderRedone.ps3')
local Buttons = require('scripts.InventoryExtenderRedone.ps3buttons')
local WindowManager = {}
''')
f.once('''    -- one start of the game to the next, and the buttons went to the window opened last. Begin where the game's own menus
    -- begin: at a chest on its side, at a merchant on the player's.
    local first = newMode == D.Modes.Container and D.Roles.Container
        or newMode == D.Modes.Barter and D.Roles.Inventory
''', '''    -- one start of the game to the next, and the buttons went to the window opened last. Begin where the game's own menus
    -- begin: on the side of the chest, the merchant, the companion.
    local first = newMode == D.Modes.Container and D.Roles.Container
        or newMode == D.Modes.Barter and (Buttons.on() and D.Roles.Trade or D.Roles.Inventory)
        or newMode == D.Modes.Companion and D.Roles.Companion
''')
f.once('''    if LTChanged or RTChanged then
        self:forEachOpenWindow(function(handler) handler:updateInputHints() end)
    end
end
''', '''    if Buttons.on() then
        Buttons.triggers(axis, LTChanged, RTChanged)
        Buttons.frame()
        return
    end
    if LTChanged or RTChanged then
        self:forEachOpenWindow(function(handler) handler:updateInputHints() end)
    end
end
''')
f.save()

# --- the world behind the windows ---------------------------------------------------------------------------------------
f = Edit(MOD + 'ui/draganddrop.lua')
f.once('''local L = require('scripts.InventoryExtenderRedone.util.logger').get 'DnD'
''', '''local L = require('scripts.InventoryExtenderRedone.util.logger').get 'DnD'
local PS3 = require('scripts.InventoryExtenderRedone.ps3')
''')
f.once('''            I.UIToolkit.setCursorPos(e.position)
            -- Update tooltip based on hovered object
            if self.draggingObject then
''', '''            I.UIToolkit.setCursorPos(e.position)
            local held = PS3.holding(I.UIToolkit.getCtx(), e.position) -- the tooltip is the selected item's
            -- Update tooltip based on hovered object
            if held then
                self.lastHoveredObject = nil
            elseif self.draggingObject then
''')
f.once('''        mousePress = async:callback(function(e)
            if e.button ~= 1 then return end
            if self.draggingObject then
''', '''        mousePress = async:callback(function(e)
            if e.button ~= 1 then return end
            if not self.draggingObject and PS3.heldClick(I.UIToolkit.getCtx()) then return end
            if self.draggingObject then
''')
f.save()

# --- toolkit ------------------------------------------------------------------------------------------------------------
f = Edit(KIT + 'toolkit.lua')
f.once('''local function onControllerButtonRepeat(button)
    if isPlayer then
''', '''local function onControllerButtonRepeat(button)
    if isPlayer then
        if ctx.ps3Layout and PS3.covered() then return end
''')
f.once('''    Controller._setControllerActiveState(true)
    if isPlayer then
        local popup = InterfaceP.Popups.getActivePopup()
        if popup then
''', '''    Controller._setControllerActiveState(true)
    if isPlayer then
        -- PS3 (ps3buttons.lua): a box of the game lies over the windows; Circle closes a prompt, not the windows below.
        if ctx.ps3Layout and (PS3.covered() or PS3.echo(button)) then return end
        if button == input.CONTROLLER_BUTTON.B then ctx.ps3Circle = true end
        local popup = InterfaceP.Popups.getActivePopup()
        if popup and ctx.ps3Layout and button == input.CONTROLLER_BUTTON.B then return popup.close() end
        if popup then
''')
f.save()

# The description beside the row that the D-pad has selected, below it or, where there is no room, above.
f = Edit(KIT + 'tooltips/player.lua')
f.once("""    local mousePos = I.UIToolkit.getCursorPos()
    local screenSize = ui.layers[ui.layers.indexOf('Popup')].size
""", """    local mousePos = I.UIToolkit.getCursorPos()
    local screenSize = ui.layers[ui.layers.indexOf('Popup')].size

    local spot = mousePos and I.UIToolkit.getCtx().ps3Spot
    if spot then
        local tall = currentTipSize and currentTipSize.y or 0
        local below = spot.y + spot.half + tall < screenSize.y - 50 or spot.y - spot.half < tall
        local y = below and math.max(4, math.min(spot.y + spot.half, screenSize.y - tall - 4)) or spot.y - spot.half
        props.position = util.vector2(spot.x, y)
        props.anchor = util.vector2(spot.x / screenSize.x, below and 0 or 1)
        fixedPositionSet = false
        return
    end
""")
f.save()

f = Edit(KIT + 'window_manager.lua')
f.once('''    local p = toolkit.getCursorPos()
    if not p then return end
''', '''    local p = toolkit.getCursorPos()
    if not p then return end
    if toolkit.getCtx().ps3Hold then return end -- PS3: the D-pad has the selection, the wand's pointer only trembles
''')
f.save()

for name in ('item_list', 'item_grid'):
    f = Edit(KIT + f'components/{name}.lua')
    f.once('''    local function applyRow(e)
''', '''    local function applyRow(e)
                if e.button == 1 and PS3.heldClick(I.UIToolkit.getCtx()) then
                    mousePressed[1] = nil
                    return
                end
''')
    f.once('''                I.UIToolkit.setCursorPos(e.position)
%s
                local btn = e.button
''' % (' ' * 16 if name == 'item_list' else ''), '''                I.UIToolkit.setCursorPos(e.position)
                if e.button == 1 and PS3.heldClick(I.UIToolkit.getCtx()) then return end

                local btn = e.button
''')
    f.once('''                I.UIToolkit.setCursorPos(e.position)
                local offset = e.offset
''', '''                I.UIToolkit.setCursorPos(e.position)
                if PS3.holding(I.UIToolkit.getCtx(), e.position) then return true end
                local offset = e.offset
''')
    f.once('''            focusLoss = async:callback(function()
                self:setHovered(nil)
''', '''            focusLoss = async:callback(function()
                if PS3.holding(I.UIToolkit.getCtx()) then return true end
                self:setHovered(nil)
''')
    kind = 'List' if name == 'item_list' else 'Grid'
    f.once(f'''function Item{kind}:beforeElementDestroy()
''', f'''-- PS3: a click on the selected item, wherever the pointer is (ps3.lua, heldClick).
function Item{kind}:ps3Click()
    local item, idx = self:getHovered()
    if item and self.ps3OnClick then self.ps3OnClick(item, idx) end
end

function Item{kind}:beforeElementDestroy()
''')
    f.once('''    self.noBorder = opts.noBorder
''', '''    self.noBorder = opts.noBorder
    self.ps3OnClick = onClicked
''')
    if name == 'item_list':
        f.once('''    if not shift or shift == 0 then return end
''', '''    if not shift or shift == 0 then return end
    PS3.hold(I.UIToolkit.getCtx(), self)
''')
    else:
        f.once('''function ItemGrid:shiftHoveredItem(shift)
''', '''function ItemGrid:shiftHoveredItem(shift)
    PS3.hold(I.UIToolkit.getCtx(), self)
''')
    f.save()

# --- settings and texts -------------------------------------------------------------------------------------------------
f = Edit(MOD + 'settings/player.lua')
f.once('''    name = 'ConfigCategoryKeybinds',
    permanentStorage = true,
    settings = {
''', '''    name = 'ConfigCategoryKeybinds',
    permanentStorage = true,
    settings = {
        {
            key = 'b_Ps3Layout',
            renderer = 'checkbox',
            name = 'Ps3Layout',
            description = 'Ps3LayoutDesc',
            default = true,
        },
''')
f.once('''            description = 'KeybindUseItemDesc',
            default = {
                { device = Device.Controller, code = BUTTON.X },
''', '''            description = 'KeybindUseItemDesc',
            default = {
                { device = Device.Controller, code = BUTTON.RightStick },
''')
f.once('''            description = 'KeybindTransferAllDesc',
            default = {
                { device = Device.Controller, code = BUTTON.RightStick },
''', '''            description = 'KeybindTransferAllDesc',
            default = {
                { device = Device.Controller, code = BUTTON.X },
''')
f.save()

f = Edit(TEXTS + 'en.yaml')
f.once('''KeybindUseItem: Use item
KeybindUseItemDesc: |-
  Instantly use the hovered inventory item.
KeybindToggleFavorite: Toggle favorite
KeybindToggleFavoriteDesc: |-
  Toggle favorite status for the hovered inventory item.
''', '''Ps3Layout: PS3 button layout
Ps3LayoutDesc: |-
  The buttons of the game's own menus: Cross uses, takes, gives, buys or sells the item, Square drops it, takes everything or makes the offer. The bar at the bottom of the screen shows them.
  Switch this off for the buttons of version 5.36.
KeybindUseItem: Pick up / Use item
KeybindUseItemDesc: |-
  In your own inventory: pick the item up to carry it. At a chest or a companion: use or equip it.
KeybindToggleFavorite: Toggle favorite
KeybindToggleFavoriteDesc: |-
  Toggle favorite status for the selected item of your own. At a corpse: dispose of it. On a companion's side: show the companion's stats.
''')
f.once('''KeybindTransferAll: Loot All
KeybindTransferAllDesc: When viewing container (or corpse) will loot all currently visible items and close window.
''', '''KeybindTransferAll: Drop / Take all / Offer
KeybindTransferAllDesc: |-
  In your own inventory: drop the item. At a chest or corpse: take everything and close the window. At a merchant: make the offer. With a companion: pick the item up to carry it.
''')
f.once('''SwapUsePickupDesc: |-
  By default,''', '''SwapUsePickupDesc: |-
  Only with the PS3 button layout switched off.
  By default,''')
f.once('''Hint_More: More Actions
''', '''Hint_More: More Actions
Hint_PS3_Carry: Pick up
Hint_PS3_Drop: Drop
Hint_PS3_PutIn: Put in
Hint_PS3_PutAll: Put all in
Hint_PS3_Give: Give
Hint_PS3_Sell: Sell
Hint_PS3_Buy: Buy
Hint_PS3_One: "{action} one"
Hint_PS3_Stack: "{action} stack"
Hint_PS3_TakeShown: Take all shown
Hint_PS3_PutDown: Put down
Hint_PS3_PutHere: Put into this window
Hint_PS3_PutBack: Put back
Hint_PS3_OtherSide: Other side
Hint_PS3_Tabs: Tabs
Hint_PS3_ChooseFavorite: Choose an item to change its favorite status.
''')
f.save()

f = Edit(TEXTS + 'ru.yaml')
f.once('''KeybindUseItem: "Использовать предмет"
''', '''Ps3Layout: "Кнопки как в меню игры (PS3)"
Ps3LayoutDesc: |-
  Кнопки как в собственных меню игры: крест использует, берёт, отдаёт, покупает или продаёт предмет, квадрат выбрасывает его, берёт всё или предлагает сделку. Подсказки показаны внизу экрана.
  Выключите, чтобы вернуть кнопки версии 5.36.
KeybindUseItem: "Поднять / использовать предмет"
''')
f.once('''KeybindTransferAll: "Взять все"
''', '''KeybindTransferAll: "Выбросить / взять все / сделка"
''')
f.once('''Hint_More: Еще
''', '''Hint_More: Еще
Hint_PS3_Carry: Поднять
Hint_PS3_Drop: Выбросить
Hint_PS3_PutIn: Положить
Hint_PS3_PutAll: Положить все
Hint_PS3_Give: Отдать
Hint_PS3_Sell: Продать
Hint_PS3_Buy: Купить
Hint_PS3_One: "{action} (1)"
Hint_PS3_Stack: "{action} (все)"
Hint_PS3_TakeShown: Взять показанное
Hint_PS3_PutDown: Положить здесь
Hint_PS3_PutHere: Положить в это окно
Hint_PS3_PutBack: Вернуть
Hint_PS3_OtherSide: Другая сторона
Hint_PS3_Tabs: Вкладки
Hint_PS3_ChooseFavorite: Выберите предмет, чтобы изменить избранное.
''')
f.save()

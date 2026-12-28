"""Expanded inventory, 5.35 -> 5.36: less script and window work for the same result. Every edit names its text once.
python -B claude/v536/mods/edit_inventory.py

scroll_bar.lua   The handle is an element of its own. A scroll step rebuilt the whole bar, some thirty widgets.
inventory.lua    Rows get their functions when somebody asks for one: 17 closures per item, most never called.
                 The sort reads an item's id once; item.id builds a new string at every call.
item_table.lua   While sorting, a column function is called once per row, not twice per comparison.
item_grid.lua    The number of icons across is worked out once per scroll step, not once per icon. Moving the highlight
                 updated the whole grid as well, which took every icon off the screen and put it back. That only kept
                 the highlight below its icon (the engine draws an updated image last); now it is updated first.
toolkit.lua      The queue for that: elements that are updated before all others of the same frame.
tooltips/*       A tooltip that shows is measured once and updated when it moves or changes, not at every frame.
textures         Six places asked the engine for a new texture record at every call and never gave it back.
helpers.lua      Name and value of a row with one look at its record.
"""
from edits import Edit

KIT = 'inventory-redone/content/scripts/uitoolkit/'
MOD = 'inventory-redone/content/scripts/inventoryextenderredone/'

# --- scroll bar --------------------------------------------------------------------------------------------------------
f = Edit(KIT + 'components/scroll_bar.lua')
f.once('''    ---@type openmw.ui.Element
    local barWrapper
''', '''    ---@type openmw.ui.Element
    local barWrapper
    -- PS3: an element of its own. Scrolling moves only this; the arrows and borders around it stay as they are.
    ---@type openmw.ui.Element
    local handle
''')
f.once('''        I.UIToolkit.queueUpdate(barWrapper)
        if not silent then this.onScroll(this.position, progress) end
''', '''        I.UIToolkit.queueUpdate(handle)
        if not silent then this.onScroll(this.position, progress) end
''')
old = '''        content = ui.content {
            {
                type = ui.TYPE.Image,
                name = 'handle',
'''
f.once('''    self._scrollProps = {
        size = calcScrollBarSize(self),
    }
''', '''    handle = ui.create {
        type = ui.TYPE.Image,
        name = 'handle',
        props = handleProps,
        events = {
            mousePress = async:callback(function(e)
                if self:isDisabled() then return true end
                if e.button == 1 then
                    ambient.playSound('menu click')
                    self.isDragging = true
                    self.dragOffset = self.horizontal and e.offset.x or e.offset.y
                end
                return true
            end),
            mouseRelease = async:callback(function(e)
                if self:isDisabled() then return true end
                if e.button == 1 and self.isDragging then
                    self.isDragging = false
                    self.dragOffset = nil
                    if self.onDragStopped then self.onDragStopped(self.position, self:getProgress()) end
                end
                return true
            end),
            mouseMove = async:callback(function(e)
                return true
            end),
        }
    }
    self._handle = handle

    self._scrollProps = {
        size = calcScrollBarSize(self),
    }
''')
f.once('''        content = ui.content {
            {
                type = ui.TYPE.Image,
                name = 'handle',
                props = handleProps,
                events = {
                    mousePress = async:callback(function(e)
                        if self:isDisabled() then return true end
                        if e.button == 1 then
                            ambient.playSound('menu click')
                            self.isDragging = true
                            self.dragOffset = self.horizontal and e.offset.x or e.offset.y
                        end
                        return true
                    end),
                    mouseRelease = async:callback(function(e)
                        if self:isDisabled() then return true end
                        if e.button == 1 and self.isDragging then
                            self.isDragging = false
                            self.dragOffset = nil
                            if self.onDragStopped then self.onDragStopped(self.position, self:getProgress()) end
                        end
                        return true
                    end),
                    mouseMove = async:callback(function(e)
                        return true
                    end),
                }
            }
        },
''', '''        content = ui.content { handle },
''')
f.once('''        self._handleProps.size = self.horizontal and v2(handleSz, width - bsz) or v2(width - bsz, handleSz)
    end
''', '''        self._handleProps.size = self.horizontal and v2(handleSz, width - bsz) or v2(width - bsz, handleSz)
        I.UIToolkit.queueUpdate(self._handle)
    end
''')
f.once('''---@return number
function ScrollBar:getPosition()
''', '''-- Whoever destroys the bar alone must not leave the handle behind.
function ScrollBar:beforeElementDestroy()
    self._handle:destroy()
end

---@return number
function ScrollBar:getPosition()
''')
f.save()

# --- rows --------------------------------------------------------------------------------------------------------------
f = Edit(MOD + 'util/helpers.lua')
f.once('''Helpers.isSoulGem = function(item)
''', '''-- PS3: getItemName and getItemValue of a new row, with one look at its record and data. The data comes back too when both
-- depend on the record alone.
Helpers.ps3NameValue = function(item, record)
    local data = item.type.itemData(item)
    if data.soul then return Helpers.getItemName(item), (Helpers.getItemValue(item)) end
    if Helpers.isGold(item) then return record.name, 1, data end
    if record.isKey then return record.name, 0, data end
    return record.name, record.value, data
end

Helpers.isSoulGem = function(item)
''')
f.save()

f = Edit(MOD + 'toolkit/inventory.lua')
f.once('''    local function isFavorited(item)
        return item ~= nil and ctx.favoriteItems[item.id] == true
    end
''', '''    -- PS3: item.id builds a new string at every call, and a sort asks some 5,000 times.
    local function sortCache(row)
        local cache = row.sortCache
        if not cache then
            cache = { id = row.item ~= nil and row.item.id or false }
            row.sortCache = cache
        end
        return cache
    end

    -- PS3: the built-in categories exclude each other, so a row is asked once which of them it belongs to (player.lua).
    local function rowKind(category, row)
        local kind = row.ps3Kind
        if kind == nil then
            kind = category.ps3Kind(row.item)
            row.ps3Kind = kind
        end
        return kind
    end
    local function inCategory(category, row)
        if category.ps3Kind then return rowKind(category, row) == category.key end
        return category.filter(row.item)
    end
''')
f.once('''                    if not indexA and category.filter(a.item) then
''', '''                    if not indexA and inCategory(category, a) then
''')
f.once('''                    if not indexB and category.filter(b.item) then
''', '''                    if not indexB and inCategory(category, b) then
''')
f.once('''                    return category.filter(row.item)
''', '''                    return inCategory(category, row)
''')
f.once('''                local disabledLookup = {}

                for i = 1, #categories do
                    local category = categories[i]
                    if category.filter ~= nil then
''', '''                local disabledLookup = {}
                local present

                for i = 1, #categories do
                    local category = categories[i]
                    if category.ps3Kind then
                        if not present then
                            present = {}
                            for j = 1, #rows do present[rowKind(category, rows[j])] = true end
                        end
                        if not present[category.key] then disabledLookup[category.key] = true end
                    elseif category.filter ~= nil then
''')
f.once('''        a.sortCache = a.sortCache or {}
        local aCache = a.sortCache --[[@as table]]
        b.sortCache = b.sortCache or {}
        local bCache = b.sortCache --[[@as table]]
''', '''        local aCache, bCache = sortCache(a), sortCache(b)
''')
f.once('''        local aFavorite = isFavorited(a.item)
        local bFavorite = isFavorited(b.item)
''', '''        local favorites = ctx.favoriteItems
        local aFavorite = favorites[aCache.id] == true
        local bFavorite = favorites[bCache.id] == true
''')
a = f.text.index('''    ---@param item openmw.Object|{stacks:openmw.Object[], totalCount:number}
    ---@param isBartered boolean
''')
b = f.text.index('''    local data = {}

    -- whose contents these rows are, for the tooltip badge: the mode's states slot decides
''')
assert a < b
f.text = f.text[:a] + '''    local facts = self.ps3Facts
    if not facts then
        facts = {}
        self.ps3Facts = facts
    end

    -- PS3: only the rows in view are drawn, so a row gets its functions when somebody asks for one. The makers are
    -- shared by all rows of a refresh. Where a row data modifier is registered, rows are complete before it sees them.
    local function counter(row)
        local virtual, itemStack = row.ps3Virtual, row.item
        if virtual then return function() return virtual.totalCount end end
        return function() return itemStack.count end
    end

    ---@type table<string, fun(row:InventoryExtenderRedone.RowData):function>
    local makers = {
        Type = function(row)
            local itemStack = row.item
            return function() return helpers.getItemTypeLabel(itemStack) or '-' end
        end,
        Damage = function(row)
            local itemStack = row.item
            return function() return helpers.getWeaponDamage(itemStack) end
        end,
        Class = function(row)
            local itemStack = row.item
            return function() return helpers.getArmorClassLabel(itemStack) end
        end,
        AR = function(row)
            local itemStack = row.item
            return function() return helpers.getArmorRating(itemStack, observer) end
        end,
        Condition = function(row)
            local itemStack = row.item
            return function() return helpers.getConditionPercentLabel(itemStack) end
        end,
        StealChance = function(row)
            local itemStack, getItemCount = row.item, counter(row)
            return function()
                return pickpocket.getStealChance(omwself, self.target, itemStack, getItemCount())
            end
        end,
        getCount = counter,
        getNonDraggedCount = function(row)
            return function() return getNonDraggedCount(row, self.role, self.mode) end
        end,
        tooltip = function(row)
            local itemStack = row.item
            local baseTip = {
                object = itemStack,
                observer = observer,
                owned = row.ps3Owned,
                --IER = IER,
            }
            return function()
                local comparison = getEquippedItemsForComparison(itemStack, ctx, observer)
                if not comparison or #comparison <= 0 then return baseTip end
                local tips = { Tooltips.createTooltipLayout(baseTip) }
                for i = 1, #comparison do
                    table.insert(tips, 1, Tooltips.createTooltipLayout({
                        object = comparison[i],
                        observer = observer,
                        isOwned = false,
                        markEquipped = true,
                    }))
                end
                local layout = {
                    type = ui.TYPE.Flex,
                    props = {
                        horizontal = true,
                    },
                    content = ui.content(tips),
                }
                return { layout = layout }
            end
        end,
        showAsEnchanted = function(row)
            local itemStack, record = row.item, row.itemRecord
            return function()
                if record.enchant then
                    return true
                end
                if configPlayer.tweaks.b_FilledGemsAppearEnchanted and Item.itemData(itemStack).soul then
                    return true
                end
                return false
            end
        end,
        isDisabled = function(row)
            return function()
                if not rowIsDisabled then return false end
                return rowIsDisabled(row, self, ctx) == true
            end
        end,
        -- built-in badge state lives on the row; a row data modifier may override these
        isFavorite = function(row)
            return memoize(function()
                return self:isFavorite(row.item)
            end)
        end,
        isStolen = function(row)
            return memoize(function()
                if not configPlayer.tweaks.b_StolenIndicator then return false end
                if self.role == 'Inventory' then
                    return I.InventoryExtenderRedone.isStolen(row.item)
                elseif self.role == 'Container' then
                    if ctx.pickpocket and ctx.pickpocket.active then return true end
                    if Container.objectIsInstance(self.target) then
                        return helpers.isStealing(omwself, self.target.owner, self.target.globalVariable)
                    end
                end
                return false
            end)
        end,
        isRestocking = function(row)
            return memoize(function()
                return configPlayer.tweaks.b_RestockingIndicator and Item.isRestocking(row.item)
            end)
        end,
    }
    local lazyRow = {
        __index = function(row, key)
            local maker = makers[key]
            if not maker then return nil end
            local value = maker(row)
            row[key] = value
            return value
        end,
    }

    ---@param item openmw.Object|{stacks:openmw.Object[], totalCount:number}
    ---@param isBartered boolean
    ---@param isVirtual boolean
    ---@param isOwned boolean
    ---@return InventoryExtenderRedone.RowData?
    local function createRowData(item, isBartered, isVirtual, isOwned)
        ---@type openmw.Object
        local itemStack = isVirtual and item.stacks[1] or item --[[@as openmw.Object]]

        -- PS3: what a record says never changes, so it is asked once per item while the window is open. A soul decides over
        -- name and value and can come and go: items with one are read anew.
        local id = itemStack.id
        local fact = facts[id]
        if fact and fact.data.soul then fact = nil end
        if not fact and not Item.isCarriable(itemStack) then return nil end

        -- the store hands back stacks a script just emptied; a row over one would be
        -- selectable but name an object that is no longer there
        local count
        if isVirtual then count = item.totalCount else count = itemStack.count end
        if (count or 0) < 1 then return nil end

        if not fact then
            local record = itemStack.type.record(itemStack)
            local weight, quality = record.weight, record.quality
            local name, value, data = helpers.ps3NameValue(itemStack, record)
            local vw = weight > 0 and (value / weight) or 0
            local vwPrecision = vw > 10 and 0 or 1
            fact = {
                data = data,
                record = record,
                weight = weight,
                Name = name,
                Quality = quality and helpers.roundToPlaces(quality, 3),
                Value = helpers.roundToPlaces(value, 1),
                Weight = helpers.roundToPlaces(weight, 2),
                VW = helpers.roundToPlaces(vw, vwPrecision),
            }
            if data then facts[id] = fact end
        end

        ---@type InventoryExtenderRedone.RowData
        local rowData = setmetatable({
            id = id,
            Name = fact.Name,
            Quality = fact.Quality,
            Value = fact.Value,
            Weight = fact.Weight,
            Weight_Total = helpers.roundToPlaces(fact.weight * count, 2),
            ['V/W'] = fact.VW,
            item = itemStack,
            itemRecord = fact.record,
            isBartered = isBartered,
            virtualStacks = isVirtual and item.stacks or nil,
            ps3Virtual = isVirtual and item or nil,
            ps3Owned = isOwned,
        }, lazyRow)

        --[[ uncomment to have bartered items look active
        if isBartered then
            rowData.isActive = function() return true end
        end
        ]]

        if #modifiers > 0 then
            for key in pairs(makers) do local _ = rowData[key] end
            setmetatable(rowData, nil)
            for i = 1, #modifiers do
                modifiers[i].modifier(rowData, ctx, self.role)
            end
        end

        return rowData
    end

''' + f.text[b:]
f.once('''    self.wnd = nil
    self.arg = nil
    local column, asc = self.table.header:getActiveColumn()
''', '''    self.wnd = nil
    self.arg = nil
    self.ps3Facts = nil
    local column, asc = self.table.header:getActiveColumn()
''')
f.save()

# --- sorting -----------------------------------------------------------------------------------------------------------
f = Edit(MOD + 'toolkit/item_table.lua')
f.once('''---@param sort UIToolkit.ColumnComparator|UIToolkit.SimpleColumnComparatorConfig|nil
---@return UIToolkit.ColumnComparator|nil
local function convertSort(sort)
''', '''-- PS3: while a table is being sorted, what each function of a row returned. A column function was called twice at
-- every comparison.
local ps3Values
local ps3None = {}
local function ps3Call(fn)
    local values = ps3Values
    if not values then return fn() end
    local value = values[fn]
    if value == nil then
        value = fn()
        if value == nil then values[fn] = ps3None else values[fn] = value end
        return value
    end
    if value == ps3None then return nil end
    return value
end

---@param sort UIToolkit.ColumnComparator|UIToolkit.SimpleColumnComparatorConfig|nil
---@return UIToolkit.ColumnComparator|nil
local function convertSort(sort)
''')
f.once('''            if type(vA) == 'function' then vA = vA() end
            if type(vB) == 'function' then vB = vB() end
''', '''            if type(vA) == 'function' then vA = ps3Call(vA) end
            if type(vB) == 'function' then vB = ps3Call(vB) end
''')
f.once('''    local comparator = col ~= nil and self.comparators[col]
    table.sort(items, function(a, b)
''', '''    local comparator = col ~= nil and self.comparators[col]
    ps3Values = {}
    table.sort(items, function(a, b)
''')
f.once('''            return result < 0
        end
        return a.id < b.id
    end)
''', '''            return result < 0
        end
        return a.id < b.id
    end)
    ps3Values = nil
''')
f.save()

# --- list --------------------------------------------------------------------------------------------------------------
e = Edit(KIT + 'components/item_list.lua')
e.once("""            layout.content = ui.content { view }
            I.UIToolkit.queueUpdate(holder.element, true)
""", """            layout.content = ui.content { view }
            -- PS3: a row that is new or only moves is drawn as it is: whoever changes a row also updates it. It was built
            -- a second time here, one frame after it had been made.
            I.UIToolkit.queueUpdate(holder.element, not state.provider.ps3TrimRows)
""")
e.save()
e = Edit(KIT + 'components/column_sorter.lua')
e.once("""    if self:isDestroyed() then return end
    self.hidden = hidden or {}
    self:updateColumnVisibility()
end
""", """    if self:isDestroyed() then return end
    -- PS3: nothing to do when the same columns stay hidden, as at most changes of category.
    local was, same = self.hidden, true
    self.hidden = hidden or {}
    for i = 1, #self.columns do
        local id = self.columns[i].id
        if not was[id] ~= not self.hidden[id] or self.hidden[id] and id == self.activeColumn then same = false end
    end
    if same then return end
    self:updateColumnVisibility()
end
""")
e.save()

# --- grid --------------------------------------------------------------------------------------------------------------
f = Edit(KIT + 'components/item_grid.lua')
f.once('''    local itemSize = state.itemSize
    local contentSize = self:getContentSize()
    if state.horizontal then
        local height = math.floor(contentSize.y / itemSize.y)
        local x = math.floor((idx - 1) / height)
        local y = idx - 1 - x * height
        return x, y
    else
''', '''    local itemSize = state.itemSize
    local across = state.ps3Across -- known while _updateScrollable places its icons
    if across then
        local line = math.floor((idx - 1) / across)
        local place = idx - 1 - line * across
        if state.horizontal then return line, place end
        return place, line
    end
    local contentSize = self:getContentSize()
    if state.horizontal then
        local height = math.floor(contentSize.y / itemSize.y)
        local x = math.floor((idx - 1) / height)
        local y = idx - 1 - x * height
        return x, y
    else
''')
f.once('''        state.provider.ps3TrimRows(self, from, to, math.max(1, math.floor(across)))
        for i = from, to do
''', '''        state.provider.ps3TrimRows(self, from, to, math.max(1, math.floor(across)))
        state.ps3Across = math.floor(across)
        for i = from, to do
''')
f.once('''            items[#items + 1] = self:_getHolder(i, item.id, view, true)
        end
        updateContent = true
''', '''            items[#items + 1] = self:_getHolder(i, item.id, view, true)
        end
        state.ps3Across = nil
        updateContent = true
''')
f.once('''    I.UIToolkit.queueUpdate(state.highlightElement)
    I.UIToolkit.queueUpdate(self.element)
''', '''    if state.provider.ps3TrimRows then
        -- PS3: whoever moves the highlight also updates the icon that lies on it, and that one is drawn later.
        I.UIToolkit.queueUpdateFirst(state.highlightElement)
        return
    end
    I.UIToolkit.queueUpdate(state.highlightElement)
    I.UIToolkit.queueUpdate(self.element)
''')
f.save()

# --- toolkit -----------------------------------------------------------------------------------------------------------
f = Edit(KIT + 'toolkit.lua')
f.once('''---@type openmw.ui.Element[]
local deepUpdateQueue = {}
''', '''---@type openmw.ui.Element[]
local deepUpdateQueue = {}

-- PS3: updated before all others of the frame. An updated image is drawn over everything that stays as it is, so what
-- has to lie below others goes first.
---@type openmw.ui.Element[]
local firstUpdateQueue = {}
''')
f.once('''    if #updateQueue == 0 and #deepUpdateQueue == 0 and #destroyQueue == 0
''', '''    if #updateQueue == 0 and #deepUpdateQueue == 0 and #firstUpdateQueue == 0 and #destroyQueue == 0
''')
f.once('''    local _destroyQueue = destroyQueue
''', '''    local _firstUpdateQueue = firstUpdateQueue
    firstUpdateQueue = {}

    local _destroyQueue = destroyQueue
''')
f.once('''    for i = 1, #_deepUpdateQueue do
''', '''    for i = 1, #_firstUpdateQueue do
        tryUpdate(_firstUpdateQueue[i])
    end

    for i = 1, #_deepUpdateQueue do
''')
f.once('''---@param element openmw.ui.Element
---@param deep boolean?
function Interface.queueDestroy(element, deep)
''', '''-- PS3: see firstUpdateQueue.
---@param element openmw.ui.Element
function Interface.queueUpdateFirst(element)
    if not element then return end
    assert(element.update)
    firstUpdateQueue[#firstUpdateQueue + 1] = element
end

---@param element openmw.ui.Element
---@param deep boolean?
function Interface.queueDestroy(element, deep)
''')
f.save()

# --- tooltips ----------------------------------------------------------------------------------------------------------
SHOW = '''-- PS3: what the element showed at its last update. It is updated when one of these changes, not at every frame.
local shown = {}
local function show()
    local layout = tooltipElement.layout
    local props = layout.props
    if shown.visible == props.visible and shown.content == layout.content and shown.position == props.position
        and shown.anchor == props.anchor then return end
    shown.visible, shown.content = props.visible, layout.content
    shown.position, shown.anchor = props.position, props.anchor
    tooltipElement:update()
end

local function update()
'''
for name in ('player', 'menu'):
    f = Edit(KIT + 'tooltips/' + name + '.lua')
    f.once('local function update()\n', SHOW)
    f.once('''        updatePosition()
        tooltipElement:update()
''', '''        updatePosition()
        show()
''')
    f.once('''        tooltipElement.layout.props.visible = false
        tooltipElement:update()
''', '''        tooltipElement.layout.props.visible = false
        show()
''')
    if name == 'player':
        f.once('''        currentTipElement = nil
        currentTipSize = nil
    end
''', '''        currentTipElement = nil
    end
    currentTipSize = nil
''')
        f.once('''        currentTipSize = (LayoutMeasure.measureLayout(tooltipElement))
''', '''        currentTipSize = currentTipSize or (LayoutMeasure.measureLayout(tooltipElement))
''')
    f.save()

# --- texture records ---------------------------------------------------------------------------------------------------
f = Edit(KIT + 'tooltips/builders.lua')
f.once('local tex = ui.texture { path = mgef.icon }', 'local tex = Toolkit.texture(mgef.icon)')
f.save()
f = Edit(MOD + 'toolkit/categoryfilter.lua')
f.once('ui.texture { path = categoryIconPath }', 'Toolkit.texture(categoryIconPath)', 2)
f.once('''    local waitingForItems = props.ps3DeferButtons
''', '''    local waitingForItems = props.ps3DeferButtons
    -- PS3: what each button was made from. A button is made again only when that has changed, or its size since.
    local made = {}
''')
f.once('''        local categoryBarContent = getCategoryBarContent()
        for i = #categoryBarContent, 1, -1 do
            auxUi.deepDestroy(categoryBarContent[i])
        end

        categoryBarContent = ui.content {}
        if compact then
            element.layout.content.topBar.content.categoryBar.content.categoryBarButtons.content = categoryBarContent
        else
            element.layout.content.categoryBar.content.categoryBarButtons.content = categoryBarContent
        end

        local categories = getCategories()
        local categoryDisabledLookup = props.getCategoryDisabledLookup and props.getCategoryDisabledLookup() or nil
        state.selectedCategory = resolveCategoryKey(state.selectedCategory, categories, categoryDisabledLookup)

        for i, category in ipairs(categories) do
            local isSelected = state.selectedCategory == category.key
            local isDisabled = isCategoryDisabled(category, categoryDisabledLookup)
''', '''        local categories = getCategories()
        local categoryBarContent = getCategoryBarContent()
        -- the number of buttons decides where each one goes
        local changed = #categories ~= #made
        if changed then
            for i = #categoryBarContent, 1, -1 do
                auxUi.deepDestroy(categoryBarContent[i])
            end

            made = {}
            categoryBarContent = ui.content {}
            if compact then
                element.layout.content.topBar.content.categoryBar.content.categoryBarButtons.content = categoryBarContent
            else
                element.layout.content.categoryBar.content.categoryBarButtons.content = categoryBarContent
            end
        end

        local categoryDisabledLookup = props.getCategoryDisabledLookup and props.getCategoryDisabledLookup() or nil
        state.selectedCategory = resolveCategoryKey(state.selectedCategory, categories, categoryDisabledLookup)

        for i, category in ipairs(categories) do
            local isSelected = state.selectedCategory == category.key
            local isDisabled = isCategoryDisabled(category, categoryDisabledLookup)
            local was = made[i]
            if was and was.category == category and was.selected == isSelected and was.disabled == isDisabled and not was.resized then
                goto unchanged
            end
            made[i] = { category = category, selected = isSelected, disabled = isDisabled }
            changed = true
            do
''')
f.once('''            categoryBarContent:add(I.UIToolkit.Interactive.makeInteractive({
''', '''            local button = I.UIToolkit.Interactive.makeInteractive({
''')
f.once('''                    relativePosition = v2((i - 0.5) / #categories, 0),
                }
            }))
        end

        if not compact then
            element.layout.content.topBar.content.selectedCategoryName.props.text = state.selectedCategory and
                (I.InventoryExtenderRedone.getCategory(state.selectedCategory).name or '') or ''
        end

        updateViewModeButton()

        element:update()
''', '''                    relativePosition = v2((i - 0.5) / #categories, 0),
                }
            })
            if was then
                auxUi.deepDestroy(categoryBarContent[i])
                categoryBarContent[i] = button
            else
                categoryBarContent:add(button)
            end
            end
            ::unchanged::
        end

        if not compact then
            local text = state.selectedCategory and
                (I.InventoryExtenderRedone.getCategory(state.selectedCategory).name or '') or ''
            local name = element.layout.content.topBar.content.selectedCategoryName.props
            if name.text ~= text then
                name.text = text
                changed = true
            end
        end

        updateViewModeButton()

        if changed then element:update() end
''')
f.once('''        for _, child in ipairs(getCategoryBarContent()) do
''', '''        for i, child in ipairs(getCategoryBarContent()) do
''')
f.once('''                    anyChanged = true
                    child.layout.content.categoryIcon.props.size = imageSizeVec''', '''                    anyChanged = true
                    made[i].resized = true
                    child.layout.content.categoryIcon.props.size = imageSizeVec''')
f.save()
f = Edit(MOD + 'player.lua')
f.once('''for _, category in ipairs(defaultCategories) do
    local categoryIconRelativePath''', '''-- PS3: these filters exclude each other and depend on the record alone, but each is a handful of engine calls. An item's
-- record is asked once which of them it meets.
local ps3Kinds = {}
local function ps3Kind(item)
    local id = item.recordId
    local kind = ps3Kinds[id]
    if kind == nil then
        kind = false
        for _, category in ipairs(defaultCategories) do
            if category.filter and category.filter ~= isFavorited and category.filter(item) then
                kind = category.key
                break
            end
        end
        ps3Kinds[id] = kind
    end
    return kind
end

for _, category in ipairs(defaultCategories) do
    local categoryIconRelativePath''')
f.once('''        hiddenColumns = category.hiddenColumns,
    }
end
''', '''        hiddenColumns = category.hiddenColumns,
        ps3Kind = category.filter and category.filter ~= isFavorited and ps3Kind or nil,
    }
end
''')
f.save()
f = Edit(MOD + 'toolkit/mode.lua')
f.once("ui.texture { path = 'icons/gold.dds' }", "Toolkit.texture('icons/gold.dds')")
f.once("ui.texture { path = 'icons/a/a_cuirass_ebon.dds' }", "Toolkit.texture('icons/a/a_cuirass_ebon.dds')")
f.save()
f = Edit(MOD + 'ui/draganddrop.lua')
f.once('ui.texture { path = object.type.record(object).icon }', 'I.UIToolkit.texture(object.type.record(object).icon)', 2)
f.save()
f = Edit(MOD + 'ui/windowmanager.lua')
f.once('''    self.ctx.dragAndDrop:stopDrag()
end
''', '''    self.ctx.dragAndDrop:stopDrag()

    -- PS3: the engine opens the two windows of a chest or a merchant in the order of a table of names, which changes from
    -- one start of the game to the next, and the buttons went to the window opened last. Begin where the game's own menus
    -- begin: at a chest on its side, at a merchant on the player's.
    local first = newMode == D.Modes.Container and D.Roles.Container
        or newMode == D.Modes.Barter and D.Roles.Inventory
    if first and Manager.getWindow(getWindowId(first)) then Manager.focusWindow(getWindowId(first)) end
end
''')
f.save()

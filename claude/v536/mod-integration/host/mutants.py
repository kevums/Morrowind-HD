"""Deliberately broken versions of the inventory edits: the host tests must notice every one. (WSL) python3 -B mutants.py"""
from pathlib import Path
import os, shutil, subprocess, sys, tempfile
HERE = Path(__file__).resolve().parent
MODS = HERE.parent
P = 'USRDIR/userdata/openmw/inventory-redone/content/scripts'
LUA = '/home/kevums/.cache/openmw-ps3/claude-v536/host-lua-plain/lua'
BAR, INV, TABLE, HELP, GRID = ('uitoolkit/components/scroll_bar.lua', 'inventoryextenderredone/toolkit/inventory.lua',
    'inventoryextenderredone/toolkit/item_table.lua', 'inventoryextenderredone/util/helpers.lua', 'uitoolkit/components/item_grid.lua')
KIT = 'uitoolkit/toolkit.lua'
LIST, HEAD = 'uitoolkit/components/item_list.lua', 'uitoolkit/components/column_sorter.lua'
CAT, PLAYER = 'inventoryextenderredone/toolkit/categoryfilter.lua', 'inventoryextenderredone/player.lua'
TIP, TIPM = 'uitoolkit/tooltips/player.lua', 'uitoolkit/tooltips/menu.lua'
M = [
 ('category', CAT, ' and was.selected == isSelected', ''),
 ('category', CAT, ' and was.disabled == isDisabled', ''),
 ('category', CAT, ' and not was.resized', ''),
 ('category', CAT, 'was.category == category and ', ''),
 ('category', CAT, '                    made[i].resized = true\n', ''),
 ('category', CAT, '        if changed then element:update() end', '        if changed and i then element:update() end'),
 ('category', CAT, '        local changed = #categories ~= #made', '        local changed = #made == 0'),
 ('category', CAT, '                auxUi.deepDestroy(categoryBarContent[i])\n                categoryBarContent[i] = button', '                categoryBarContent[i] = categoryBarContent[i]'),
 ('category', INV, 'if not present[category.key] then', 'if present[category.key] == false then'),
 ('category', INV, 'if category.ps3Kind then return rowKind(category, row) == category.key end', 'if category.ps3Kind then return rowKind(category, row) ~= false end'),
 ('category', PLAYER, 'if category.filter and category.filter ~= isFavorited and category.filter(item) then', 'if category.filter and category.filter(item) then'),
 ('category', PLAYER, 'ps3Kind = category.filter and category.filter ~= isFavorited and ps3Kind or nil', 'ps3Kind = category.filter and ps3Kind or nil'),
 ('category', PLAYER, "        ps3Kinds[id] = kind\n", "        ps3Kinds[1] = kind\n        kind = ps3Kinds[1]\n        ps3Kinds[id] = next(ps3Kinds, 1) and kind or kind\n        ps3Kinds[id:sub(1, 2)] = kind\n"),
 ('inventory', INV, "        if fact and fact.data.soul then fact = nil end\n", ""),
 ('inventory', INV, "            if data then facts[id] = fact end\n", "            facts[id] = fact\n            fact.data = fact.data or itemStack.type.itemData(itemStack)\n"),
 ('inventory', INV, "if not fact and not Item.isCarriable(itemStack) then return nil end", "if fact and not Item.isCarriable(itemStack) then return nil end"),
 ('inventory', INV, "helpers.roundToPlaces(fact.weight * count, 2)", "helpers.roundToPlaces(fact.Weight * count, 2)"),
 ('inventory', INV, "itemRecord = fact.record", "itemRecord = facts[id].record"),
 ('inventory', INV, 'if not indexB and inCategory(category, b) then', 'if not indexB and inCategory(category, a) then'),
 ('tooltip', TIP, ' and shown.content == layout.content', ''),
 ('tooltip', TIP, ' and shown.position == props.position', ''),
 ('tooltip', TIP, '        and shown.anchor == props.anchor then', '        then'),
 ('tooltip', TIP, 'if shown.visible == props.visible and ', 'if '),
 ('tooltip', TIP, '    currentTipSize = nil\n', ''),
 ('tooltip', TIPM, ' and shown.content == layout.content', ''),
 ('scroll', BAR, '        I.UIToolkit.queueUpdate(handle)\n', ''),
 ('scroll', BAR, '        I.UIToolkit.queueUpdate(self._handle)\n', ''),
 ('scroll', BAR, '    self._handle:destroy()\n', ''),
 ('scroll', BAR, "                    self.isDragging = true\n                    self.dragOffset", "                    self.dragOffset"),
 ('scroll', BAR, "    I.UIToolkit.queueUpdate(self.element)\n    self:setPosition(self.position)", "    self:setPosition(self.position)"),
 ('inventory', INV, 'local aFavorite = favorites[aCache.id] == true', 'local aFavorite = favorites[bCache.id] == true'),
 ('inventory', INV, 'cache = { id = row.item ~= nil and row.item.id or false }', 'cache = { id = false }'),
 ('inventory', INV, "return function() return helpers.getArmorRating(itemStack, observer) end", "return function() return helpers.getArmorRating(itemStack, observer) or 0 end"),
 ('inventory', INV, "        isRestocking = function(row)", "        isRestockin = function(row)"),
 ('inventory', INV, "        if virtual then return function() return virtual.totalCount end end\n", ""),
 ('inventory', INV, "            setmetatable(rowData, nil)\n", ""),
 ('inventory', INV, "            for key in pairs(makers) do local _ = rowData[key] end\n", ""),
 ('inventory', INV, "owned = row.ps3Owned", "owned = row.isOwned"),
 ('inventory', INV, "(value / weight) or 0", "(value / weight) or 1"),
 ('inventory', INV, "return helpers.getItemTypeLabel(itemStack) or '-'", "return helpers.getItemTypeLabel(itemStack)"),
 ('inventory', HELP, "    if record.isKey then return record.name, 0, data end\n", ""),
 ('inventory', HELP, "    if Helpers.isGold(item) then return record.name, 1, data end\n", ""),
 ('inventory', HELP, "    if data.soul then return Helpers.getItemName(item), (Helpers.getItemValue(item)) end\n", ""),
 ('inventory', TABLE, "    ps3Values = {}\n", "    ps3Values = ps3Kept or {}\n    ps3Kept = ps3Values\n"),
 ('inventory', TABLE, "    local value = values[fn]\n", "    local value = values[1]\n    values[1] = value or fn()\n"),
 ('inventory', TABLE, "    if value == ps3None then return nil end\n", ""),
 ('inventory', GRID, "if state.horizontal then return line, place end\n        return place, line", "if state.horizontal then return place, line end\n        return line, place"),
 ('inventory', GRID, "local place = idx - 1 - line * across", "local place = idx - line * across"),
 ('list', LIST, "            I.UIToolkit.queueUpdate(holder.element, not state.provider.ps3TrimRows)\n", ""),
 ('list', HEAD, "    if same then return end\n", "    if same or true then return end\n"),
 ('list', HEAD, " or self.hidden[id] and id == self.activeColumn then", " then"),
 ('list', HEAD, "if not was[id] ~= not self.hidden[id] or", "if was[id] and not self.hidden[id] or"),
 ('list', HEAD, "if not was[id] ~= not self.hidden[id] or", "if not was[id] and self.hidden[id] or"),
 ('list', HEAD, "    self.hidden = hidden or {}\n    for i = 1, #self.columns do\n", "    for i = 1, #self.columns do\n"),
 ('grid', GRID, "I.UIToolkit.queueUpdateFirst(state.highlightElement)", "I.UIToolkit.queueUpdate(state.highlightElement)"),
 ('grid', GRID, "        I.UIToolkit.queueUpdateFirst(state.highlightElement)\n", ""),
 ('grid', KIT, "    for i = 1, #_firstUpdateQueue do\n        tryUpdate(_firstUpdateQueue[i])\n    end\n\n", ""),
 ('grid', KIT, "    for i = 1, #_firstUpdateQueue do\n        tryUpdate(_firstUpdateQueue[i])\n    end\n\n    for i = 1, #_deepUpdateQueue do\n        local element = _deepUpdateQueue[i]\n        tryUpdate(element)\n        deepElementCallback(element.layout, tryUpdate)\n    end\n",
  "    for i = 1, #_deepUpdateQueue do\n        local element = _deepUpdateQueue[i]\n        tryUpdate(element)\n        deepElementCallback(element.layout, tryUpdate)\n    end\n    for i = 1, #_firstUpdateQueue do\n        tryUpdate(_firstUpdateQueue[i])\n    end\n"),
 ('grid', KIT, "#firstUpdateQueue == 0 and ", ""),
]


def run(test, old, new, seeds):
    for s in seeds:
        r = subprocess.run([LUA, str(HERE / (test + '_test.lua')), str(old), str(new), str(s)], capture_output=True, text=True)
        if r.returncode:
            return (r.stderr.strip().splitlines() or ['?'])[0][-110:]


M = [m for m in M if len(sys.argv) < 2 or m[0] == sys.argv[1]]   # python3 mutants.py [scroll|inventory|tooltip|grid|category|list]
with tempfile.TemporaryDirectory() as t:
    old, new = Path(t) / 'old', Path(t) / 'new'
    shutil.copytree(MODS.parent / 'work/stage535' / P, old)
    shutil.copytree(old, new)
    shutil.copytree(Path(os.environ.get('FILES') or MODS / 'files') / P, new, dirs_exist_ok=True)
    for test in dict.fromkeys(m[0] for m in M):
        assert not run(test, old, new, range(1, 7)), run(test, old, new, range(1, 7))
    missed = 0
    for i, (test, name, a, b) in enumerate(M):
        good = (new / name).read_bytes()
        text = good.decode().replace('\r\n', '\n')
        assert text.count(a) == 1, (i, text.count(a), a)
        (new / name).write_bytes(text.replace(a, b).encode())
        found = run(test, old, new, range(1, 7))
        (new / name).write_bytes(good)
        missed += not found
        print('%2d %-9s %s' % (i, test, found or 'NOT NOTICED: ' + a.strip()[:90]))
    print('missed', missed, 'of', len(M))
    sys.exit(bool(missed))

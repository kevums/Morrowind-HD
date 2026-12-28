"""5.39 (the owner's "Yes, add it", 2026-12-22): a companion drinks (or eats) what is used in their own pack.

Until 5.38 "Use" in the share window means the player: a potion in the companion's pack is drunk by the player (run cured539). So a companion who
lost all strength to a curse cannot be helped with potions. With this change R3 (DualShock 3) on a potion or an ingredient in the companion's pack
gives it to the companion; with the wand Square does it, T still picks the item up. Everything else is used by the player as before. "PS3 button
layout" switched off: as before for everything.

  go.py --patch claude/v539/drink/drink.py       test copies of the scripts
"""
from pathlib import Path

BASE = 'USRDIR/userdata/openmw/inventory-redone/content/'
S = 'scripts/inventoryextenderredone/'
CHANGES = {
    S + 'ps3buttons.lua': [
        ("""function M.press(handler, place, row)
    local name = M.action(handler, place)
""", """--- Who takes a potion or an ingredient used in a companion's own pack: the companion. Nil: the player uses the item, as everywhere else.
function M.eater(handler, row)
    if not (row and M.on() and handler.mode == MODE.Companion and handler.role == ROLE.Companion) then return nil end
    if types.Potion.objectIsInstance(row.item) or types.Ingredient.objectIsInstance(row.item) then return handler.target end
end

function M.press(handler, place, row)
    local name = M.action(handler, place)
"""),
        ("""    if not row then row, index = handler.table:getHovered() end
    asked = name
""", """    if not row then row, index = handler.table:getHovered() end
    -- the wand has no button of its own for Use: Square gives a companion what they can drink or eat, T still picks it up
    if name == 'carry' and place == 'all' and PS3.profile() ~= 0 and M.eater(handler, row) then name = 'use' end
    asked = name
"""),
        ("""    add(text(handler, 'all'), find(binds.c_TransferAll))
""", """    local all = text(handler, 'all')
    if wand and handler.mode == MODE.Companion and handler.role == ROLE.Companion then all = l10n 'Hint_PS3_CarryOrDrink' end
    add(all, find(binds.c_TransferAll))
"""),
    ],
    S + 'toolkit/inventory.lua': [
        ("""        core.sendGlobalEvent('IER_UseItem', {
            object = row.item,
            actor = omwself,
""", """        local eater = Buttons.eater(self, row)
        if eater then
            ui.showMessage(core.l10n(D.L10N)(types.Potion.objectIsInstance(row.item) and 'UI_Msg_PS3_Drinks' or 'UI_Msg_PS3_Eats',
                { name = eater.type.record(eater).name, item = row.item.type.record(row.item).name }))
        end
        core.sendGlobalEvent('IER_UseItem', {
            object = row.item,
            actor = omwself,
            eater = eater,
"""),
    ],
    S + 'global.lua': [
        ("""    IER_UseItem = function(props)
""", """    IER_UseItem = function(props)
        if props.eater then -- PS3: a companion drinks or eats something out of their own pack
            core.sendGlobalEvent('UseItem', { object = props.object, actor = props.eater })
            queueDelayedJob(function()
                props.actor:sendEvent('IER_Update')
            end, 2)
            return
        end
"""),
    ],
    'l10n/inventoryextenderredone/en.yaml': [
        ("Hint_PS3_Drop: Drop\n", "Hint_PS3_CarryOrDrink: \"Pick up (potion: drink)\"\nHint_PS3_Drop: Drop\n"
         "UI_Msg_PS3_Drinks: \"{name} drinks: {item}\"\nUI_Msg_PS3_Eats: \"{name} eats: {item}\"\n"),
    ],
    'l10n/inventoryextenderredone/ru.yaml': [
        ("Hint_PS3_Drop: Выбросить\n", "Hint_PS3_CarryOrDrink: \"Поднять (зелье: выпить)\"\nHint_PS3_Drop: Выбросить\n"
         "UI_Msg_PS3_Drinks: \"{name} пьёт: {item}\"\nUI_Msg_PS3_Eats: \"{name} ест: {item}\"\n"),
    ],
}


def edited(read):
    """{name in the package: new text}; read(name) gives 5.38's text."""
    out = {}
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
    root, = [p for p in Path(root).rglob('inventory-redone') if (p / 'content/scripts').is_dir()]
    base = root / 'content'
    for name, text in edited(lambda n: (base / n[len(BASE):]).read_bytes().decode('utf-8')).items():
        (base / name[len(BASE):]).write_bytes(text.encode('utf-8'))

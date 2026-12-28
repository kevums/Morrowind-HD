"""go.py --patch: the correction for items that could not be put down outside the own pack, and the trace of trace.py. For test copies only.

The own pack opens when the engine says its page is up, a frame after the change of mode (ps3.lua, sync). onUiModeChanged has then already asked
which windows allow an item in the hand, found none open, and switched the area outside the windows off. It is asked again when a window opens or closes.
What the D-pad has selected stays selected while the wand moves outside the windows, as it did while the area was off, and Cross means "use" there
as well: the engine marks a click as Cross when the button comes up, the area asked when it went down (5.37, at a chest too). And with a wand the area looks
at the world behind it eight times a second, not in every frame."""
from pathlib import Path

OLD_ALLOWED = """            if handler and handler.drag and handler.drag.allowed then
                return true
            end
        end
    end
    return false
end
"""
NEW_ALLOWED = OLD_ALLOWED + """
-- PS3: the own pack opens when its page is up, a frame after the change of mode, and it goes when another page comes. The area outside
-- the windows follows it, or an item in the hand could not be put down there.
local function syncDropArea()
    local drag = WindowManager.ctx.dragAndDrop
    if not Buttons.on() or not drag.wrapper or configPlayer.misc.b_TooltipCompatibilityMode then return end
    local allowed = dragAllowed()
    if (drag.wrapper.layout.props.relativeSize.x > 0) ~= allowed then drag:setWrapperEnabled(allowed) end
end
"""
OLD_SHOW = """            flags = openedMode and openedMode.event and openedMode.event.flags,
        })
    end
end
"""
NEW_SHOW = """            flags = openedMode and openedMode.event and openedMode.event.flags,
        })
        syncDropArea()
    end
end
"""
OLD_HIDE = """    Manager.close(getWindowId(role), force)
end
"""
NEW_HIDE = """    Manager.close(getWindowId(role), force)
    syncDropArea()
end
"""
OLD_MOVE = """            local layerSize = ui.layers[ui.layers.indexOf('DragBlocker')].size
            self:getHoveredGameObject(v2(e.position.x / layerSize.x, e.position.y / layerSize.y))
            I.UIToolkit.setCursorPos(e.position)
            local held = PS3.holding(I.UIToolkit.getCtx(), e.position) -- the tooltip is the selected item's
"""
NEW_MOVE = """            I.UIToolkit.setCursorPos(e.position)
            -- PS3: what the D-pad has selected stays selected, and the tooltip is that item's, until the pointer moves in a window.
            local held = PS3.holding(I.UIToolkit.getCtx())
            local now = core.getRealTime()
            if held then
                self.hoveredObject, self.hitPos = nil, nil
            elseif PS3.profile() == 0 or not self.ps3Looked or now - self.ps3Looked >= 0.125 then
                -- A wand moves the pointer in every frame, and every look at the world behind the windows costs a ray through all of it.
                self.ps3Looked = now
                local layerSize = ui.layers[ui.layers.indexOf('DragBlocker')].size
                self:getHoveredGameObject(v2(e.position.x / layerSize.x, e.position.y / layerSize.y))
            end
"""
OLD_POINTER = """            if self.draggingObject and not self.hitPos then
                self.wrapper.layout.content.dropPointer.props.relativeSize = v2(1, 1)
                self.wrapper:update()
            else
                self.wrapper.layout.content.dropPointer.props.relativeSize = v2(0, 0)
                self.wrapper:update()
            end
"""
NEW_POINTER = """            local dropPointer = self.wrapper.layout.content.dropPointer.props
            local size = self.draggingObject and not self.hitPos and v2(1, 1) or v2(0, 0)
            if dropPointer.relativeSize ~= size then
                dropPointer.relativeSize = size
                self.wrapper:update()
            end
"""
OLD_PRESS = """            if not self.draggingObject and PS3.heldClick(I.UIToolkit.getCtx()) then return end
"""
NEW_PRESS = """            -- PS3: with the D-pad's selection the click means that item. Cross or T, the engine says when the button comes up.
            self.ps3Held = not self.draggingObject and PS3.holding(I.UIToolkit.getCtx())
            if self.ps3Held then return end
"""
OLD_PRESSED = """                    ui.setConsoleSelectedObject(self.hoveredObject)
                end
            end
        end)
    }
"""
NEW_PRESSED = """                    ui.setConsoleSelectedObject(self.hoveredObject)
                end
            end
        end),
        mouseClick = async:callback(function()
            if self.ps3Held then PS3.heldClick(I.UIToolkit.getCtx()) end
            self.ps3Held = false
        end)
    }
"""
CHANGES = {'windowmanager': ((OLD_ALLOWED, NEW_ALLOWED), (OLD_SHOW, NEW_SHOW), (OLD_HIDE, NEW_HIDE)), 
           'draganddrop': ((OLD_MOVE, NEW_MOVE), (OLD_POINTER, NEW_POINTER), (OLD_PRESS, NEW_PRESS), (OLD_PRESSED, NEW_PRESSED))}


def patch(root):
    for name, edits in CHANGES.items():
        path = next(Path(root).rglob(f'inventoryextenderredone/ui/{name}.lua'))
        text = path.read_text(encoding='utf-8').replace('\r\n', '\n')
        for old, new in edits:
            assert text.count(old) == 1, (name, text.count(old), old)
            text = text.replace(old, new)
        path.write_text(text, encoding='utf-8', newline='\n')
    space = {}
    trace = Path('claude/v537/drop/trace.py')
    exec(compile(trace.read_text(encoding='utf-8'), str(trace), 'exec'), space)
    space['patch'](root)

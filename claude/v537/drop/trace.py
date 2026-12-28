"""go.py --patch: says in the log what the area outside the windows does (draganddrop.lua of the inventory mod). For test copies only."""
from pathlib import Path


def patch(root):
    path = next(Path(root).rglob('inventoryextenderredone/ui/draganddrop.lua'))
    text = path.read_text(encoding='utf-8').replace('\r\n', '\n')

    def once(old, new):
        nonlocal text
        assert text.count(old) == 1, (text.count(old), old)
        text = text.replace(old, new)

    once("function DragAndDrop:setWrapperEnabled(enabled)\n", "local seen = {}\nlocal function tell(key, value)\n    if seen[key] ~= value then seen[key] = value print('[P536] DRAG '..key..' '..value) end\nend\n"
         "function DragAndDrop:setWrapperEnabled(enabled)\n    print('[P536] DRAG wrapper '..tostring(enabled))\n")
    once("            I.UIToolkit.setCursorPos(e.position)\n",
         "            I.UIToolkit.setCursorPos(e.position)\n            tell('move', tostring(self.draggingObject ~= nil)..' hit='..tostring(self.hitPos)..' over='..tostring(self.hoveredObject and self.hoveredObject.recordId))\n")
    once("        mousePress = async:callback(function(e)\n            if e.button ~= 1 then return end\n",
         "        mousePress = async:callback(function(e)\n            print('[P536] DRAG press button='..tostring(e.button)..' carried='..tostring(self.draggingObject and self.draggingObject.recordId)..' hit='..tostring(self.hitPos))\n"
         "            if e.button ~= 1 then return end\n")
    once("function DragAndDrop:dropAtFeet(object, count, callback)\n", "function DragAndDrop:dropAtFeet(object, count, callback)\n    print('[P536] DRAG feet '..tostring(object.recordId))\n")
    once("function DragAndDrop:dropAt(object, count, position)\n", "function DragAndDrop:dropAt(object, count, position)\n    print('[P536] DRAG at '..tostring(position))\n")
    once("function DragAndDrop:getHoveredGameObject(position)\n", "local rays, since = 0, 0\nfunction DragAndDrop:getHoveredGameObject(position)\n    rays = rays + 1\n    if core.getRealTime() - since > 5 then print('[P536] DRAG rays '..rays..' in '..math.floor(core.getRealTime() - since)..' s') rays, since = 0, core.getRealTime() end\n")
    path.write_text(text, encoding='utf-8', newline='\n')

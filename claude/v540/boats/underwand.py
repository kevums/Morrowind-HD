"""go.py --patch claude/v540/boats/underwand.py : the reset button of a run's own copy 18 pixels higher.

The emulator's made-up wand cannot be turned: its pointer stays at (639, 359) of 1280 x 720. There the button is under it."""


def patch(root):
    from pathlib import Path
    page = next(Path(root).rglob('scripts/Watercraft/settings-menu.lua'))
    text = page.read_text(encoding='utf-8')
    old = "paragraph(L('ResetDocks')),gap(20),button"
    assert text.count(old) == 1
    page.write_text(text.replace(old, "paragraph(L('ResetDocks')),gap(2),button"), encoding='utf-8', newline='\n')

# WP1438: main menu and Mod Config

The PS3 main menu uses centered, borderless gold text buttons over the existing
Morrowind background, following the supplied reference. Hover/controller focus
brightens the text; pressed and disabled states have distinct colors. Sizes
adapt to the viewport. Desktop menu rendering remains unchanged.

The title-screen order is **Continue, New, Load, Options, Mod Config, Exit**.
Continue requests the newest save across characters using the existing deferred
load route. Continue and Load are disabled when there are no saves. In a running
game, Continue resumes play and Save is retained when saving is allowed; character
creation still respects the existing save restriction. Controller navigation
skips disabled entries and keeps the established visible-widget focus behavior.

Mod Config opens a modal list with **TES3MP** first. Its details state that
integration is incomplete, and **Start TES3MP (unavailable)** is disabled.
It does not attempt a connection, start a session, or change multiplayer code.

The remaining entries come from OpenMW's live Lua settings-page registry.
They use the existing LuaAdapter, preserving each page's controls and callbacks.
Pages are refreshed when opening the dialog; selection also checks registry
identity to avoid dispatching a stale list index after script changes. Back,
Circle, or Start closes the dialog, detaches its page, and restores focus to
Mod Config. The pointer remains available for Lua controls. D-pad up/down
selects mods while the list is focused, right advances focus, and left returns
to the list. Scrolling supports pages larger than the available area.

## Adding future Lua mods

Use the ordinary enabled `.omwscripts` mechanism and the existing
`openmw.interfaces.Settings.registerPage` / `registerGroup` APIs. Menu scripts
can register pages before a save is loaded; their groups require
`permanentStorage = true`. Player/global pages appear when those scripts register
them. Custom registered UI pages can carry their own callbacks. No native menu
edit is needed for each new mod, and existing Options script pages remain intact.
Permanent Lua storage continues to be written by the engine at normal shutdown.

## Source and assets

- `platform/ps3/ui/MainMenuModel.hpp`: menu order, availability, and geometry.
- `platform/ps3/ui/ModConfigDialog.hpp`: native modal and Lua-page integration.
- `config/ui-wp1438`: button skin and Mod Config layout.
- `overlays/openmw-0.51.0/wp1438-ps3-main-menu.patch`: engine changes against the
  retained WP1400 main-menu implementation, preserving its later startup tracing.

`tools/prepare_mainmenu_wp1438.py SOURCE PRIOR BASELINE OUTPUT` layers these
changes over the WP1437 candidate, retaining the cursor, keyboard, and wallpaper
work. Here PRIOR is `artifacts/diagnostics/wp1437-ui-qol-source-v5` and BASELINE
is the WP1436 native candidate identity. The final combined source is
`artifacts/diagnostics/wp1438-mainmenu-source-v2`. Its `payload` directory contains
the two new MyGUI resources for future package staging. The WP1437 private
wallpaper payload remains separate and must also be included at packaging time.

`tools/check_mainmenu_wp1438.py SOURCE CANDIDATE BASELINE OUTPUT` uses recorded
Ninja dependencies to find every consumer of the changed MainMenu header and
compiles them into isolated objects. The enlarged class requires rebuilding
both mainmenu.cpp and windowmanagerimp.cpp; an old window-manager object must
not be mixed with the new menu. The final result is recorded under
`artifacts/diagnostics/wp1438-mainmenu-objects-v2/result.json`.
Both native consumers compiled successfully. The overlay also passes its
reverse-application check against the final combined source.

Host tests cover no-save, saved-game, character-creation, and running-game menu
states; menu bounds at 480p, 720p, and 1080p; XML button states; and the disabled
multiplayer/read-only status controls. The C++ model test uses ASan and UBSan.

No EBOOT linking, package generation, RPCS3 run, or hardware visual validation
is part of this change. Existing hardware packages and source build objects
remain untouched.

# ADR 0320: Own PS3 native-menu focus and save confirmation

## Status

Accepted for the RPCS3 implementation boundary. Physical PS3 single-player stability and correct world rendering remain open.

## Context

The WP1166 physical milestone proved that the native menu and audio could run and that Load Game could reach the ship before a later crash. It did not prove New Game, stable play, or correct world rendering.

RPCS3 could load the post-character-generation fixture, but repeated attempts to create an ordinary save appeared to select the wrong menu item. Action tracing showed that the in-game menu retained the title menu's Load focus. MyGUI restored that stale focus after OpenMW attempted to focus Return. Save then exposed a second transition problem: controller mode had already generated a valid filename, but focusing the edit box opened the PS3 OSK and consumed confirmation input.

## Decision

The PS3 menu keeps its own current button identifier over the ordered visible buttons. Opening the title menu seeds Load when a save exists, otherwise New Game. Opening the in-game menu seeds Return. D-pad input advances this owned state and writes the resulting focus into MyGUI; MyGUI's restored key-focus value is not read back as the navigation source.

Controller-mode Save focuses OK after generating the default filename. The OSK is not opened automatically. The Save/Load dialog also disables gamepad-cursor interception while controller menus are enabled.

PS3-only action traces remain at the menu, dialog, and save-dispatch boundaries until hardware stability is established.

## Consequences

- One D-pad edge selects exactly one visible native menu item.
- The in-game sequence starts at Return, so two Down edges select Save Game.
- A controller-generated save can be confirmed without an unnecessary OSK round-trip.
- RPCS3 now proves authentic title Load, ordinary in-game Save, process restart, and authentic title reload of the created save.
- This does not prove the equivalent sequence is stable on physical PS3, does not repair the physical status-9 crash, and does not prove correct world geometry.
- TES3MP remains parked behind the base single-player gates.

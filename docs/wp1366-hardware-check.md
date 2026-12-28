# WP1366 v2.41 hardware test

This update carries the menu submission fixes, local-map/minimap rendering,
deferred global-map exploration updates, name-entry fix and configured
controller movement labels. It retains timeout/reconnect handling and the
conservative nearby rendering settings: gamepad, 720p mono, 4096 fog distance,
with distant terrain and object paging disabled.

The package and final audit pass. Install the signed
[WP1366 v2.41 update](../artifacts/updates/wp1366-v2.41-maps-new-game/openmw-ps3-wp1366-v2.41-maps-new-game-update.gnpdrm.pkg)
over the existing **OMWP00010** installation. Do not uninstall first. The update
contains no owner game data or save fixtures. It starts at the main menu and
uses a fresh `OPENMWPS3-W1366` pre-game settings profile.

Suggested hardware checks:

1. Load the same save used for the good gameplay-FPS report. Open and close
   inventory and compare responsiveness.
2. Open Local Map and World Map, then walk a short distance and check that the
   marker and explored area update. Check the HUD minimap too.
3. Start New Game, enter a name with the XMB keyboard, accept it and confirm the
   name pane. Let the guard approach and finish speaking, then dismiss the
   movement tutorial and try moving and looking around.
4. Let the controller time out, reconnect it and check that controls recover.

The accepted map evidence covers initial mono rendering and a short movement
within one cell. Cell crossing, map pan/zoom and exploration persistence after
save/reload remain unverified. Full ordinary character creation and the
character preview remain open. The tutorial's original mouse-look wording is
still present. These are development-test limits, not claims that New Game is
complete or that the frame-rate targets have been met on hardware.

For failures, retain `/dev_hdd0/tmp/openmw_ps3_w1366_*.txt` and
`openmw_ps3_wp1366_*.txt`, plus the existing engine log if available.
Package: **26,596,112 bytes**, SHA-256
`ea6e03c5226ce921f98714f48efbe7246e16be70fa0a6ed39983525f606066d6`.
The final audit is `reports/input/wp1366-hardware-package.json`. The exact image
passed ordinary name entry and a later tutorial-confirmation/forward-movement
run in RPCS3 (44 scoped checks each). The first movement probe pressed before
the scripted tutorial; that failed capture remains recorded. No hardware FPS
or full character-creation claim follows from these checks.

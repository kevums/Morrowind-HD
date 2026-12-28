# WP1369 v2.42 hardware test

Hardware feedback, 2026-09-20: the user reports New Game freezes and 720p
frame-packed freezes after restart once the display switches to 3D. These
paths are not accepted on PS3. Diagnosis is tracked in
`docs/wp1370-hardware-freezes.md`; no corrected package has yet been delivered.

This update adds the native inventory character/clothing/weapon preview fix.
It retains the menu submission changes, local/minimap rendering, deferred global
map updates, ordinary name-entry fix and controller prompts from v2.41.
The conservative defaults remain gamepad, 720p mono and 4096 fog distance,
with distant terrain and object paging disabled.

Install the signed
[WP1369 v2.42 update](../artifacts/updates/wp1369-v2.42-preview-new-game/openmw-ps3-wp1369-v2.42-preview-new-game-update.gnpdrm.pkg)
over the existing **OMWP00010** installation. Do not uninstall first. The package
contains no owner game data or save fixtures. It boots to the main menu and
uses a fresh `OPENMWPS3-W1369` pre-game settings profile.

Suggested hardware checks:

1. Load the save used for the good gameplay-FPS report. Open inventory and
   confirm that the character, clothing and equipped weapon appear; close it
   and compare menu/gameplay responsiveness.
2. Check Local Map, World Map and the HUD minimap. Walk a short distance and
   check the player marker and explored area.
3. Start New Game, enter a name with the XMB keyboard, accept it and confirm
   the name pane. Wait for the guard to finish speaking, dismiss the movement
   tutorial, and follow him toward the ship exit. Record the first failing step.
4. Let the controller time out, reconnect it, and check control recovery.

RPCS3 verifies inventory preview/open-close on the source image and ordinary
name entry/tutorial/movement on this exact isolated update image. The timed
ship-route test did not reach the exit, so race/class/birthsign/review and full
character creation/save-reload remain unverified. Map coverage is initial mono
rendering and short movement inside one cell; cell crossing, pan/zoom,
exploration persistence and stereo remain open. No hardware FPS claim is made.
The original tutorial mouse-look wording is still present.

For failures, retain `/dev_hdd0/tmp/openmw_ps3_w1369_*.txt` and
`openmw_ps3_wp1369_*.txt`, plus the engine log if available.
Package: **26,612,112 bytes**, SHA-256
`8704160bc28462aedcc73ef97b8c7ee2349f1126b9bd51d5cb954f0e94c799fe`.
Final audit: `reports/input/wp1369-hardware-package.json`. All 398 package
payloads match the tested stage. The overall port goal remains active.

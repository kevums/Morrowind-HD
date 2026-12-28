# WP1362 v2.40 hardware update

Status: packaged and independently verified for hardware testing.

Install [the v2.40 update](../artifacts/updates/wp1362-v2.40-menu-map-name-entry/openmw-ps3-wp1362-v2.40-menu-map-name-entry-update.gnpdrm.pkg)
over the existing OpenMW PS3 title. Do not uninstall first.

Size: 26,576,400 bytes. SHA-256:
`f24c111d160a5ceb05254ab4cd40e4c21fc454f0e5c0dd075fd27fd0a97e5822`.

This update combines the menu cache correction and offscreen-pane clipping,
visible global-map terrain/coastline, and the XMB name-keyboard focus fix.
Its title ID remains OMWP00010. The intended installation is over the existing
title without uninstalling; the package contains no owner game archives,
masters or saves. It retains a main-menu-first launch and uses the fresh
OPENMWPS3-W1362 pre-game profile. Defaults remain gamepad, 720p mono, 4096-unit
view distance/weather fog, distant terrain and object paging disabled.

Hardware check:

1. Reach the main menu and load the same existing save used for WP1353.
2. Compare menu responsiveness at the same location/camera, including the
   global Map tab, then close the menu and check normal gameplay.
3. Try New Game, enter a name in the XMB keyboard, accept it and confirm the
   game dialog. Continue character creation and retain the exact failure
   step if anything prevents reaching normal gameplay.
4. Check controller timeout/disconnect recovery.

The global Map is repaired in the current RPCS3 evidence. Local maps/minimap
background and actor-preview rendering still need a native offscreen producer.
Ordinary name entry and the visible prison ship also pass with this exact
combined hardware executable. Full chargen and ship exit remain unaccepted.
The movement tutorial still displays missing controller binding names. These
remain follow-up work.

In the same-tab RPCS3 comparison, offscreen clipping skips 356 of 534 menu
batches and cuts UI submission from 31.474 to 9.918 ms. This is not a measured
hardware FPS result or acceptance of the final 60/30 FPS targets.

Matching boot logs for the new isolated image will use
`/dev_hdd0/tmp/openmw_ps3_w1362_*.txt` and `openmw_ps3_wp1362_*.txt`.

The exact executable passes all 36 menu/reconnect/upgrade-isolation checks
(137.102 seconds) and all 43 ordinary New Game/name-entry/capture checks
(494.508 seconds). Both RPCS3 sessions are CLOSED, with 398 package payloads
and six owner files audited, configuration/input restored, and the shared
lease released. The later ship capture is pixel-hash verified and visually
inspected. These are emulator results; physical FPS and timeout recovery
still need hardware testing.

Final package verification passes in `reports/input/wp1362-hardware-package.json`:
398 files, 63 directories, title OMWP00010/version 02.40, matching tested
executable/manifest, and no owner masters, archives, saves or private diagnostic
keys. All source and packaged payloads match. Packaging session 25803 exits 0.
This promotes the hardware delivery; production-source integration remains
based on WP1350 with the audited WP1362 combined candidate.

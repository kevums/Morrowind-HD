# WP1369: preview update and ordinary New Game follow-up

WP1369 isolates the accepted WP1368 native inventory-preview fix for a
menu-first development hardware update. Version 02.42 uses title OMWP00010
and a fresh OPENMWPS3-W1369 settings profile. The stable nearby/fog settings
remain, with distant terrain and object paging disabled.

## Native image and staging

The source is WP1368 nativepack-v2, identity
`1e2a5ebe29f9c87a4fb5613657d941521d5af089a92f020398627e1cf9679ea1`. Its 39 selected units and 585 imports
are independently audited. WP1369 changes 152 fixed-length boot/profile strings;
all five executable sections are unchanged. The reconstruction check passes.
Isolated EBOOT: `cf1764c95b7235de2fe6bbb3374f7c8bd0985736aeff320aff139be84131e39e`.
The owner-content-free stage has 398 payloads and contains no save fixtures.

Preparation, finalization and verification use the WP1369 tools; no rebuild of
the older ROOT baseline is involved. The accepted inventory preview/open-close
capture belongs to the pre-isolation WP1368 image. Exact WP1369 name/tutorial/movement runtime acceptance and development package
promotion pass below; full New Game remains unaccepted.

## Ordinary New Game route probe

The test starts from the ordinary main menu and sends external controller input
through RPCS3. Name entry retains the accepted timing. Tutorial confirmation is
at 490 seconds; movement starts at 505. The timed route compensates for the
initial -20-degree camera yaw recorded by the older CLOSED ship traversal,
then approximates the ship pathgrid. It ends with a turn and a single activation
attempt. A native capture is requested at 575 seconds.

This is a route experiment, not an assertion of ship exit. It reads no guest
state, writes no player coordinates, and enables no internal chargen driver.
Legacy diagnostic files are deliberately retained to test the boot isolation;
only the private renderer-capture key is enabled. The runner independently
checks all 398 payloads and six owner files after shutdown and restores the
input profile, emulator configuration and title junction.

## Menu cost follow-up

`reports/renderer/wp1369-menu-cost-review-v1.json` attributes the accepted
WP1368 CLOSED inventory run. Over 61 menu samples after three transition
samples, UI submission has a 17.136 ms median and world callback 115.303 ms
in the static PPU interpreter. There are 12 geometry uploads, zero capacity
evictions and zero texture uploads per median menu frame. Only three preview
redraws are recorded across the whole 256-sample run. The render timing scopes
overlap and must not be added together. This is neither a controlled speed
comparison nor hardware FPS evidence.

The next performance review should examine repeated UI shader/state submission
and preserved world rendering cost. Full map transitions, stereo previews,
hardware menu FPS and full character creation/save-reload remain unaccepted.

## Runtime and delivery status

The WP1369 runtime is CLOSED after 614.288 seconds. All 44 scoped structural
checks pass, as do all 398 payload/six owner-file checks and input/config/title
restoration. Zero fatal/ENOMEM reports. The inherited generic session gate is
still false. The native image was pixel-hash verified, converted losslessly,
and viewed. Name entry, tutorial dismissal and actual movement pass; ship
geometry, lantern, crates and two NPCs render. The final viewpoint remains
near the starting cabin. No exterior cell or race-dialog event occurred.
The timed route is a failed ship-exit experiment, not a chargen success.

For the next route probe, do not reuse the initial straight-north leg blindly:
the older successful closed path first moved from (61,-135) toward (95,27),
shifting right before proceeding up the corridor. WP1369 omitted that initial
lateral alignment. This is a candidate explanation, not a proven collision or
camera diagnosis. Keep the failed route and its evidence intact.

The signed development update and independent final audit pass. It contains
398 payloads, 63 directories and no owner data or save fixtures. Package size:
26,612,112 bytes. SHA-256:
`8704160bc28462aedcc73ef97b8c7ee2349f1126b9bd51d5cb954f0e94c799fe`.
See `docs/wp1369-hardware-check.md` and `reports/input/wp1369-hardware-package.json`.
Latest delivered package is now WP1369 v2.42. Production-source baseline remains
WP1350; do not rebuild unmodified ROOT and assume it contains this candidate.
All OpenMW runtime/helper/build/package processes are closed and the shared
lease released. The overall port goal remains active.

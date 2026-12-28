# WP1405 v2.50 stereo composition hardware candidate

WP1405 packages the audited WP1403 renderer change over the WP1402 v2.49
hardware payload. The change updates the stereo composition shader constant
before binding its program, rather than rewriting it for each eye after bind.
The New Game loader diagnostics and prior controller, menu, map and save
changes are retained. This remains a hardware test candidate: neither the
physical stereo freeze nor the New Game freeze is confirmed fixed.

The native EBOOT is unchanged from the WP1404 emulator tests:
`036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66`.
The candidate's profile and most log filenames remain **W1403**, while the
installable package title/version is **WP1405 / 02.50**. The first-interior
loader trace retains its **W1402** filename.

## Validation and package state

The native build/audit and boot isolation are documented in
[WP1403](wp1403-composition-order.md). The ten-minute frame-packed saved-world
test and four inspected native images are documented in
[WP1404](wp1404-composition-runtime.md).

The sequential observation is now closed after **605.167 seconds**, with all
49 scoped checks passing. First-flip command/backend labels both reach 2876.
All four native 1280x720 captures pass their FNV, byte-count and lossless PNG
conversion checks and were visually inspected after closure. The early capture
still streams building meshes; the three later captures show nearby buildings,
terrain, sky, NPCs and HUD. Initial-clear RGB (32,64,255) pixels are zero in all
four frames. See the [closed assessment](../reports/input/wp1404-sequential-review-v1.json)
and [visual record](../reports/input/wp1404-sequential-visual-v1.json).

Session 1094 exited 0. Its four owned processes stopped, and an independent
exclusive lease probe passed with the shared lock retained. All 402 fixture
payloads, six owner files and required restoration checks pass. The inherited
generic session gate remains false; this is a saved-world rendering smoke
test, not full gameplay acceptance. No controller/UI commands were issued.

The package is complete:

`artifacts/updates/wp1405-v2.50-stereo-composition/openmw-ps3-wp1405-v2.50-stereo-composition-update.gnpdrm.pkg`

- Size: **26,634,400 bytes**.
- SHA-256: `56b5a4aaeb54f80622218b25f4abdd21cf99546dd45b6d972c81d19f33c23318`.
- Title ID: `OMWP00010`; version: `02.50`; settings profile: `OPENMWPS3-W1403`.
- 398 files, 63 directories, 461 package entries.

Packaging session 35532/runner 40996 and independent audit session 9455 exited
0. The packaging runner stopped and its shared lease was independently probed
available, with the lock retained. The [package audit](../reports/input/wp1405-hardware-package.json)
verifies all 398 raw payloads and the finalized package header/checksum.
Compared with WP1402, 395 payloads are unchanged; EBOOT and PARAM.SFO change,
and the passive package label is replaced. The menu-first configuration is
unchanged, with no game data, save fixture, startup test script or private
capture keys included. No native rebuild or production baseline promotion
occurred.

The packaging tool requires both completed assessments, matching visual
records, closed processes, and the exact tested EBOOT before creating the stage.
It derives from the previous hardware workflow, and its source derivation was
reconstructed independently before packaging. The [completion record](../reports/input/wp1405-completion-v1.json)
ties these results to the delivered file.

## Hardware test procedure

Install the finalized `.gnpdrm.pkg` over
the existing OMWP00010 installation. Do not uninstall. No game content or saves
are included. The separate W1403 settings profile starts in gamepad/720p mono
unless that profile has already been configured on the console.

1. Test **New Game first in 720p mono** so the first-interior diagnostic covers
   the starting ship. Preserve `openmw_ps3_w1402_cell_load_trace.txt` and
   `openmw_ps3_w1375_new_game_trace.txt` from `/dev_hdd0/tmp` afterward.
2. Test 720p frame-packed and frame-sequential modes separately, including the
   required restart for the selected display mode. For each run preserve
   `openmw_ps3_w1403_rsx_init_trace.txt`,
   `openmw_ps3_w1403_video_transition_trace.txt`,
   `openmw_ps3_w1372_rsx_wait_trace.txt` and
   `openmw_ps3_w1374_gpu_progress.txt` from `/dev_hdd0/tmp`.
3. Copy each run's logs before launching again. Record the selected mode,
   whether the menu/world appeared, and whether the PS button still responded.

RPCS3 can establish startup, command completion and captured rendering for
these observations. These tests do not establish physical display timing,
sequential eye alternation, Move operation, full expansion gameplay or target
frame rates.

The sequential native still captures are taken after composing eye 0 and before
its first presentation. The source then waits for that flip, composes eye 1,
and presents again. The first-frame GPU observation ends at the first completed
flip. Consequently neither those stills nor that first-flip marker alone proves
that the right eye is displayed or that a television alternates the eyes.

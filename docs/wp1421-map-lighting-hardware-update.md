# WP1421 v2.54 map-lighting hardware update

Install over the existing **OMWP00010** installation. Do not uninstall the
game. Installed game content and saves are outside this update's payload.
The owner's original intro remains included, so this is a private hardware
test package.

Package:

`artifacts/updates/wp1421-v2.54-map-lighting/openmw-ps3-wp1421-v2.54-map-lighting-update.gnpdrm.pkg`

- Title/version: **OpenMW PS3 WP1421 Map Lighting / 02.54**.
- Size: **52,611,920 bytes** (50.17 MiB).
- SHA-256: `6134b21fbaebb143522e2645bda667de5a237b5d8f57221498d206771853197c`.
- EBOOT: `a2a107adc0ad276347909215fcf918a2f5456e2a058d8ff7b6de0ae37d50bb5e`.
- Settings profile: **OPENMWPS3-W1420**, initially gamepad/720p mono unless
  that profile has already been configured on the console.

The map camera now retains its own sun light when there are no point lights.
Explored nighttime map areas are visibly brighter in the closed RPCS3
comparison. The exact packaged executable passes all 40 scoped runtime checks
and produces 12 successful local-map captures. Both compared runs retain
visible world buildings, terrain, NPCs and smoke. Unexplored map areas remain
black. This does not establish complete map behavior, stereo or physical FPS.
See [WP1420](wp1420-map-camera-sun.md) for the source and native evidence.

The update retains the prior New Game, original intro and bounded movie-queue
changes. Its menu-first configuration, settings and intro are unchanged from
WP1418. New Game/character creation were previously checked in the WP1417/1419
executable; the WP1420 executable has not repeated that whole route. Physical
New Game and stereo freeze resolution remain unverified.

Only EBOOT and SFO change among shared filenames, and the passive release
label is replaced. The other **396 payloads** are unchanged from WP1418.
The package has **399 files, 68 directories and 467 entries**, with no saved
game, diagnostic startup fixture or private capture/automation key. The only owner file
included is `userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik`.
Packaging performs no native rebuild.

Packaging session 46722 and independent audit session 6475 both exit 0.
Every raw package payload is hash-verified, along with SFO identity, sizes,
the finalized package header and checksums. All 396 retained payloads and the
WP1418 baseline remain unchanged. The package audit is
`reports/input/wp1421-hardware-package.json`; the completion seal is
`reports/input/wp1421-completion-v1.json`.

## Hardware test

1. Install the finalized `.gnpdrm.pkg` over the existing installation.
2. Start in **720p mono**. Confirm the main menu appears, then test New Game
   through the intro, name entry and character creation. If using an existing
   save, check the local Map tab, especially at night and after walking.
3. Try saving and loading. The previously observed black Load thumbnail is
   a separate memory-admission issue; this update does not address it.
4. If loading freezes, copy these files from `/dev_hdd0/tmp` before launching
   again:
   - `openmw_ps3_w1375_new_game_trace.txt`
   - `openmw_ps3_w1402_cell_load_trace.txt`
   - `openmw_ps3_w1412_startup_scripts.txt`
   - `openmw_ps3_w1413_reference_cache.txt`
   - `openmw_ps3_w1372_rsx_wait_trace.txt`
   - `openmw_ps3_w1374_gpu_progress.txt`
5. For a boot/display freeze, also copy `openmw_ps3_w1420_startup_trace.txt`,
   `openmw_ps3_w1420_rsx_init_trace.txt`,
   `openmw_ps3_w1420_video_transition_trace.txt` and
   `openmw_ps3_w1420_frame_lifecycle.txt`.

Report the last visible screen, approximate wait, PS-button response and any
missing requested files. The older diagnostic numbers are intentional; the
package version is WP1421.

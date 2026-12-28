# WP1423 v2.55 save-preview hardware update

Install over the existing **OMWP00010** installation. Do not uninstall the
game. Installed game content and saves are outside this update's payload.
The owner's original intro remains included, so this is a private hardware
test package.

Package:

`artifacts/updates/wp1423-v2.55-save-preview/openmw-ps3-wp1423-v2.55-save-preview-update.gnpdrm.pkg`

- Title/version: **OpenMW PS3 WP1423 Save Preview / 02.55**.
- Size: **52,612,432 bytes** (50.18 MiB).
- SHA-256: `5ca9f1f081d903d94e92c28458508f646c0037ca7d6ae8df1a04db83f64a6928`.
- EBOOT: `a989beca111ea1c08f17256954cf60fe6eb74bac765a1340c249b902a5e19562`.
- Settings profile: **OPENMWPS3-W1422**, initially gamepad/720p mono unless
  that profile has already been configured on the console.

This update addresses valid save thumbnails being rejected when memory is
low. It bounds JPEG scratch to 160 KiB and reduces the decoding allowance
from 1 MiB to 320 KiB, while retaining the 8 MiB reserve. The actual Load
dialog passes the previously recorded low-memory boundary in a host harness.
The exact executable passes all 56 scoped RPCS3 checks: the original saved
character loads, its preview displays at the title and pause menus, and
cancelling returns to gameplay. The native capture was hash-verified and
visually inspected. RPCS3 did not reproduce the original lowest memory value.

The previous map-lighting, New Game, intro and bounded movie-queue changes
are retained. The menu-first configuration, settings and intro remain
identical to WP1421. This executable has not repeated the full New Game route,
map-lighting comparison or stereo test. Physical New Game/stereo freeze
resolution and FPS remain unverified. The separate Time Played formatting
issue is still present. See [WP1422](wp1422-save-preview-budget.md) for the
source, memory accounting, runtime evidence and limitations.

Among shared filenames, only EBOOT and PARAM.SFO change; the passive release
label is replaced. The other **396 payload files** are identical to WP1421.
The stage has **399 files, 68 directories and 467 entries**. No saved game,
diagnostic startup fixture, private capture key, ESM or BSA is included. The
only owner file included is
`userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik`.
Packaging performs no native rebuild.

Packaging session 55915 and independent audit session 22680 both exit 0.
Every raw package payload is hash-verified, along with its inventory, SFO,
sizes, finalized package header and checksum. WP1421's stage remains
unchanged. Audit: `reports/input/wp1423-hardware-package.json`; completion:
`reports/input/wp1423-completion-v1.json`. The package payload manifest is
`ed88eed6a4c9272dbd4ba16085be8434c9d2d4b2ee001090b0ff844d259623f6`.

## Hardware test

1. Install the finalized `.gnpdrm.pkg` over the existing installation.
2. Start in **720p mono** and confirm the main menu appears.
3. Open Load and check the preview of an existing save. Load it, reopen
   Load from the pause menu, then cancel back to gameplay. A nighttime save
   should show a dark scene with visible objects, rather than an empty image.
4. Test New Game through the intro, name entry and character creation.
5. If loading freezes, collect these files from `/dev_hdd0/tmp` before
   launching again:
   - `openmw_ps3_w1375_new_game_trace.txt`
   - `openmw_ps3_w1402_cell_load_trace.txt`
   - `openmw_ps3_w1412_startup_scripts.txt`
   - `openmw_ps3_w1413_reference_cache.txt`
   - `openmw_ps3_w1372_rsx_wait_trace.txt`
   - `openmw_ps3_w1374_gpu_progress.txt`
6. For boot/display failure, also collect every `openmw_ps3_w1422_*.txt`
   file, especially startup, RSX initialization, video transition and frame
   lifecycle traces. The engine diagnostic number is WP1422; the package is
   WP1423. This update introduces no new stereo fix.

Include the last visible screen, approximate wait, PS-button response and
which requested files are missing when reporting a failure.

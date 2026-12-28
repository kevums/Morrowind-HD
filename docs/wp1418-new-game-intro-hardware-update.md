# WP1418 v2.53 New Game intro hardware update

Install over the existing **OMWP00010** installation. Do not uninstall the
game. Existing game masters, archives, content, and saves are outside this
update's payload. The update includes the original intro from this owner's
local Morrowind installation, making this a private hardware test package.

Package:

`artifacts/updates/wp1418-v2.53-new-game-intro/openmw-ps3-wp1418-v2.53-new-game-intro-update.gnpdrm.pkg`

- Title/version: **OpenMW PS3 WP1418 New Game Intro / 02.53**.
- Size: **52,609,888 bytes** (50.17 MiB).
- SHA-256: `7a159411737b5fe4fad887b79c47145454fe1bd6d27900de9aec20d151150f0f`.
- EBOOT: `88d5f3de811b7309a1afdeb6e494d85b4facb7d7dc1205e6994b51d51b264866`.
- Fresh settings profile: **OPENMWPS3-W1417**, initially gamepad/720p mono
  unless that profile has already been configured on the console.

## What changed

The New Game movie now resolves to the original `mw_intro.bik`. Bink RDFT
audio decoding is enabled in the minimal FFmpeg build. The PS3 decoded-frame
queue is bounded to two frames plus its protected display slot, reducing the
intro's queue storage ceiling from 59.77 MiB to 3.52 MiB. Desktop queue size
is unchanged. Earlier startup-reference cache, renderer, and input changes
remain included.

The intro is installed at:

`/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/media/Video/mw_intro.bik`

No separate movie-copy step is required. This is the only file below
`userdata` in the package. It contains no save, automated character-creation
fixture, private framebuffer-capture key, or other owned game files.

## Verification and limits

The packaged EBOOT and movie mapping exactly match WP1417's closed RPCS3
tests. Ordinary New Game completes full intro playback in 59.345005 seconds.
Controller Start ends the second run's movie after 30.788164 seconds, and a
native capture shows Jiub inside the prison ship with the empty Name dialog.
Both runs pass all 53 scoped checks without fatal, ENOMEM, or movie-frame
allocation errors. The inherited shell-session result remains false; its
unrelated session contract is not substituted for these scoped observations.
See [WP1417](wp1417-bounded-movie-queue.md) for the exact runtime record.

Packaging session 44717 and independent audit session 9584 exit 0. Every
raw package payload is verified, along with SFO identity, file sizes, the
finalized package header, and checksums. The package has 399 files and 68
directories (467 entries). It retains 394 WP1414 payloads unchanged, changes
EBOOT/config/SFO, replaces the passive version label, and adds the owner's
intro. Packaging performs no native rebuild. The audit is recorded in
`reports/input/wp1418-hardware-package.json`; its completion seal is
`reports/input/wp1418-completion-v1.json`.

Physical New Game freeze resolution is **not yet established**. The earlier
WP1400 freeze had reached the first interior; the newly restored intro exposed
a separate movie-queue memory problem. Full character creation, physical
loading time/FPS, audible output/A-V synchronization, and current stereo modes
remain unverified. WP1416's failed out-of-memory candidate remains rejected.

## Hardware test

1. Install the finalized `.gnpdrm.pkg` over the existing installation.
2. Use **720p mono** and select **New Game** from the main menu.
3. Let the intro finish on the first attempt. Check for the ship and Name
   dialog, then try entering a name. On a separate attempt, test **Start**
   during the intro to skip it.
4. Before launching again, copy these files from `/dev_hdd0/tmp`:
   - `openmw_ps3_w1375_new_game_trace.txt`
   - `openmw_ps3_w1402_cell_load_trace.txt`
   - `openmw_ps3_w1412_startup_scripts.txt`
   - `openmw_ps3_w1413_reference_cache.txt`
5. If it freezes, also copy `openmw_ps3_w1372_rsx_wait_trace.txt` and
   `openmw_ps3_w1374_gpu_progress.txt`. Record the last visible screen,
   approximate wait, and whether the PS button responds.

Return this attempt's files, noting any missing files. The executable keeps
the older diagnostic filenames intentionally; the package itself is WP1418.

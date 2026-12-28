# WP1414 v2.52 New Game hardware test update

Install this package over the existing **OMWP00010** installation. Do not
uninstall the game. Game content and saves are not included or replaced.
The update keeps the menu-first configuration and uses the separate
**OPENMWPS3-W1413** settings profile, initially gamepad/720p mono unless that
profile has already been configured on the console.

Package:

`artifacts/updates/wp1414-v2.52-new-game-cache/openmw-ps3-wp1414-v2.52-new-game-cache-update.gnpdrm.pkg`

- Title/version: **OpenMW PS3 WP1414 New Game Cache / 02.52**.
- Size: **26,640,976 bytes**.
- SHA-256: `0408472c9b4901d14f9bc544bdee4be6fbe504447eaaa45bae8f7939e0cc5688`.
- EBOOT: `38f80c4e39208563b011ed886bc1de26845bdf1522f6e9c547f3e48d698317d5`.

## Change and evidence

The update packages the exact WP1413 executable tested through ordinary
menu-driven New Game. A bounded cache avoids repeated scans of cells that
cannot contain the requested reference. It frees its 608 KiB payload after
startup. Possible matches, moved/deleted references, leases, and allocation
failure retain the original lookup behavior. Existing renderer, controller,
save, and cell-load changes are retained.

The closed RPCS3 observation passes 62 scoped loader checks and reaches the
prison-ship Name dialog, confirmed in a verified native frame. The cache
reports 76,829 skipped static scans and no errors. Startup took 126.12 seconds
versus 271.29 in the previous observation. The pair is **not a controlled
benchmark**: script ordering differs and the new run executes bloodmoonScript
once more. The strict comparator remains rejected. See the
[WP1413 record](wp1413-startup-reference-cache.md) for exact counts and limits.

This does **not** establish that the physical New Game freeze is fixed. The
reported WP1400 hardware stall had already reached the first interior; the
cache addresses repeated startup lookups. Complete character creation, the
missing intro movie mapping, physical loading time, and gameplay FPS remain
unverified. Stereo modes have not been retested with this executable.

The package retains 395 WP1410 payloads unchanged. EBOOT and PARAM.SFO change,
and the passive version label is replaced. There are 398 files, 63 directories,
and 461 package entries. It contains no owner data, save fixture, automated
character-creation keys, AI toggle, or private framebuffer-capture key.
Packaging performs no native rebuild. This is a hardware test candidate;
neither the production baseline nor the full port goal is marked complete.

Packaging session 19260 and independent audit session 23199 both exited 0.
The audit verifies every raw payload, the unchanged base files, SFO identity,
finalized package header, and checksum. Its record is
`reports/input/wp1414-hardware-package.json`. The completion seal binds that
audit to the closed WP1413 runtime and retained strict-comparison rejection.

## Hardware test

1. Install the finalized `.gnpdrm.pkg` over the current installation.
2. Launch **720p mono** and select **New Game** from the main menu. Check
   whether it reaches the ship and Name dialog, then whether name entry works.
3. Before launching again, copy these files from `/dev_hdd0/tmp`:
   - `openmw_ps3_w1375_new_game_trace.txt`
   - `openmw_ps3_w1402_cell_load_trace.txt`
   - `openmw_ps3_w1412_startup_scripts.txt`
   - `openmw_ps3_w1413_reference_cache.txt`
4. If it freezes, also copy `openmw_ps3_w1372_rsx_wait_trace.txt` and
   `openmw_ps3_w1374_gpu_progress.txt`, and record the last visible screen,
   approximate wait, and whether the PS button responds.

The cache summary is written at startup-scope exit, so it can be absent when
startup stalls. Note missing files rather than substituting logs from an older
run. The package version is WP1414; its executable intentionally retains
W1413/W1412/W1402/W1375 trace names.

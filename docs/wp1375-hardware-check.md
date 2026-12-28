# WP1375 v2.45 New Game and GPU diagnostic

This update adds checkpoints for the New Game freeze and retains the first-frame
GPU diagnostics for the stereo boot freeze. **Neither freeze is confirmed fixed.**

Install the signed
[v2.45 diagnostic update](../artifacts/updates/wp1375-v2.45-new-game-gpu-diagnostic/openmw-ps3-wp1375-v2.45-new-game-gpu-diagnostic-update.gnpdrm.pkg)
over **OMWP00010** without uninstalling. It contains no owner game data or saves.
It uses a fresh `OPENMWPS3-W1375` pre-game profile, initially gamepad/720p mono,
and keeps the conservative fog and distant-terrain configuration.

Test the failures separately, saving each run's logs before launching again:

1. In 720p mono, select New Game. Record the last visible screen and whether
   input still responds. Preserve
   `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt` and, if present, the engine
   log `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`.
2. Select 720p frame-sequential, restart, and record whether the menu appears.
   Preserve `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt` and
   `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`.
3. If also testing frame-packed, keep that run in a separate folder. The same
   two GPU/wait logs apply. Keep other `openmw_ps3_w1375_*.txt` startup files with
   each run if available.

The **w1374 GPU** and **w1372 wait** filenames are intentional. File logging
closes each record, but a frozen/powered-off console may still lose recent
writes; report a missing file as missing. An older trace must not be treated as
evidence of a fresh run. New Game's trace only starts when New Game is selected.

The exact image passes 50 scoped RPCS3 checks, completes all 40 New Game
checkpoints, accepts ordinary OSK name entry and renders the starting ship.
That does not establish physical compatibility, full character creation or FPS.
The emulator fixture lacks the intro movie, so movie playback remains untested.
Stereo rendering code is unchanged from v2.44; stereo was not rerun on this
v2.45 image. The hardware tests above are still needed to locate the stalls.

Independent package identity and checksum:
`reports/input/wp1375-hardware-package.json`.

Package size: **26,617,216 bytes**. SHA-256:
`1ad04fae13d9bca5fe29544e89daf2be77795151efa09358eba67238a98736cf`.

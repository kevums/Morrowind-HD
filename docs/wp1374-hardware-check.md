# WP1374 v2.44 first-frame GPU diagnostic

This update records GPU progress through the first frame to investigate the
reported stereo boot freezes. **A hardware freeze fix is not yet confirmed.**
New Game is unchanged and its separate freeze remains unresolved.

Install the signed
[v2.44 diagnostic update](../artifacts/updates/wp1374-v2.44-first-frame-gpu-diagnostic/openmw-ps3-wp1374-v2.44-first-frame-gpu-diagnostic-update.gnpdrm.pkg)
over **OMWP00010**. Do not uninstall first.
The package includes no game data or saves. The fresh pre-game profile is
`OPENMWPS3-W1374`, initially gamepad/720p mono, with the existing conservative
fog and distant-terrain settings.

1. Confirm the main menu in mono.
2. Select 720p frame-sequential, restart, and record whether it reaches the menu.
3. Copy the following files before another launch can replace them:
   `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt` and
   `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`.
4. Keep the other `openmw_ps3_w1374_*.txt` files with that result. If testing
   frame-packed too, save its logs in a separate folder.

The wait trace deliberately retains **w1372** in its filename. The new GPU
trace distinguishes command processing from completion of rendering. Its
extra ordering can change first-frame timing; reaching the menu would be a
useful result, but would still need investigation before calling it a fix.

The engine log for the separate New Game failure is:
`/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`.
If the previous failed run's copy is available, preserve it before relaunching.
There is no need to repeat New Game solely for this GPU diagnostic.

The exact image reaches the title menu in CLOSED RPCS3 observations of mono,
sequential and frame-packed modes. All 42 scoped checks pass per run; the GPU
checkpoints complete and captured menu pixels match v2.43. These observations
do not establish physical 3D output, world rendering, FPS or New Game.

Package size: **26,615,840 bytes**. SHA-256:
`b33ac0b20a7db2e06f990d77ae419f81e447c124217c60f9aa74d52f27f41127`.
Independent package audit: `reports/input/wp1374-hardware-package.json`.

# WP1381 v2.46 main-scene clear hardware candidate

This candidate corrects ownership and coordinates of the main-camera clear for
each stereo eye. It removes the blue horizon strip in the inspected RPCS3
scenes and retains New Game and first-frame GPU diagnostics. **The physical
New Game and stereo freezes are not confirmed fixed.**

Install the signed
[v2.46 update](../artifacts/updates/wp1381-v2.46-main-scene-clear/openmw-ps3-wp1381-v2.46-main-scene-clear-update.gnpdrm.pkg)
over the existing installation **without uninstalling**.

The payload retains the delivered menu-first configuration, conservative fog,
disabled distant terrain and disabled object paging. It includes no owner game
assets or saves. The package keeps title ID **OMWP00010** for installation over
the existing installation without uninstalling.

The executable is unchanged from the WP1379 candidate tested in mono 720p,
720p frame-packed, 720p sequential and 1080p SBS. Its fresh pre-game profile is
therefore **OPENMWPS3-W1379**, even though the package version is WP1381 v2.46.
It initially selects gamepad and 720p mono; older pre-game profiles remain intact.

Test the two failures separately and preserve each run's logs before launching
again:

1. In 720p mono, select New Game. Record the last visible screen and whether
   input responds. Preserve
   `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt` and the engine log
   `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`, if present.
2. Select 720p frame-sequential, restart, and record whether the menu appears.
   Preserve `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt` and
   `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`.
3. If testing frame-packed too, keep that run in a separate folder. The same
   GPU/wait logs apply. Include `openmw_ps3_w1379_*.txt` startup/handoff files
   with each run if available.

The mixed **w1379/w1375/w1374/w1372** filenames are intentional. New Game's
trace starts only after selecting New Game. A frozen console can lose recent
file writes; identify missing files and do not substitute an older run's trace.

The earlier stereo observations establish visible rendering in RPCS3, with
40 scoped checks per mode. Sequential still images do not prove eye alternation
or physical display timing. Full character creation, local-map correctness,
physical compatibility and target FPS remain open.

The exact hardware payload also passes 50 scoped New Game checks in RPCS3,
completes all 40 startup checkpoints, accepts ordinary keyboard/name confirmation
and renders the starting ship after tutorial dismissal. The intro movie is
missing from the emulator fixture, so playback remains untested. The tutorial's
mouse-look wording also remains incomplete for gamepad.

Package size: **26,618,240 bytes**. SHA-256:
`d80275608256e9cd9ba51f78eaad06bf0e1d6b28fc0f67d8b2b90a543bfe5b44`.

Independent package audit: `reports/input/wp1381-hardware-package.json`.

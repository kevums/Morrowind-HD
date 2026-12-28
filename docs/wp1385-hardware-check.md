# WP1385 v2.47 controller release hardware candidate

This update corrects a PS3 controller event route that could retain stick
movement after opening and closing a menu. The old image reproduced continuous
camera rotation in RPCS3; this executable remained still after the same input
and accepted subsequent look and inventory input.

Install the signed
[v2.47 update](../artifacts/updates/wp1385-v2.47-controller-release/openmw-ps3-wp1385-v2.47-controller-release-update.gnpdrm.pkg)
over the existing **OMWP00010** installation, without uninstalling.
The update includes no game assets or saves. It retains menu-first startup,
conservative fog, disabled distant terrain and disabled object paging.

The executable was built as WP1383; the package is WP1385 v2.47. Its fresh
pre-game settings profile is **OPENMWPS3-W1383**, initially gamepad/720p mono.
Earlier profiles remain intact. This version does not establish a fix for
controller disconnection/reconnection, the map, hardware FPS or the reported
physical New Game/stereo freezes.

Suggested checks, separately:

1. In 720p mono, select New Game. The exact package payload reached the starting
   ship, accepted an on-screen keyboard name, and dismissed the first tutorial
   in RPCS3. One short confirmation press needed a longer retry. Full character
   creation and release/save/reload remain outside this package's validation.
2. During gameplay, hold the right stick, open pause, release the stick, and
   close pause. Check that the camera stays still, then responds to fresh input.
   Also check normal inventory opening and return to gameplay.
3. If testing stereo, test sequential and frame-packed in separate runs and
   preserve each run's logs before relaunching. Stereo was not retested on this
   controller image; earlier main-camera clear tests used its predecessor.

Relevant log paths remain:

- New Game: `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`.
- GPU progress: `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt`.
- RSX waits: `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`.
- Startup/handoff: `/dev_hdd0/tmp/openmw_ps3_w1383_*.txt`.
- Engine: `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`, if present.

Mixed w1383/w1375/w1374/w1372 filenames are intentional. New Game's trace starts
after selecting New Game. A hard freeze can lose recent writes; preserve missing
files as missing rather than using another run's trace.

The tutorial still mentions mouse look. Intro movie playback is untested because
the emulator fixture lacks that resource. RPCS3 static-interpreter timing does
not measure PS3 hardware performance. The physical 3D timing and eye alternation
remain unverified.

Package identity and full hash are recorded in
`reports/input/wp1385-hardware-package.json` and the package's `SHA256SUMS`.
Size: **26,618,880 bytes**. SHA-256:
`314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02`.

# WP1372 v2.43 diagnostic hardware update

This package adds persistent checkpoints to locate the reported 720p
frame-packed and New Game freezes. **Neither freeze is confirmed fixed.**
It retains v2.42's rendering, input and gameplay code apart from the small
renderer logging change. It never treats an unfinished GPU operation as done.

Install the signed
[v2.43 diagnostic update](../artifacts/updates/wp1372-v2.43-renderer-stall-diagnostic/openmw-ps3-wp1372-v2.43-renderer-stall-diagnostic-update.gnpdrm.pkg)
over the existing **OMWP00010** installation. Do not uninstall first. The
package includes no owner game data or saves. It uses a fresh pre-game settings
profile, `OPENMWPS3-W1372`, and retains the conservative gamepad/720p mono/4096
fog defaults with distant terrain and object paging disabled.

1. Start in 720p mono and confirm the main menu. Test New Game separately and
   note its last visible screen if it freezes.
2. Select 720p frame-packed in the pre-game settings, restart the game and
   reproduce the reported 3D failure.
3. After each failed run, copy the logs below before launching the game again.
   Keep New Game and 3D results in separate folders; another launch can replace
   the checkpoint files.

From `/dev_hdd0/tmp/`, collect:

- `openmw_ps3_w1372_rsx_wait_trace.txt`
- `openmw_ps3_w1372_rsx_init_trace.txt`
- `openmw_ps3_w1372_video_transition_trace.txt`
- `openmw_ps3_w1372_video_confirmation_trace.txt`, if present

Other `openmw_ps3_w1372_*.txt` / `openmw_ps3_wp1372_*.txt` files and the engine
log are useful too. The new wait trace distinguishes video configuration,
first flip/flush and prolonged renderer waits. A missing or truncated record
is not itself proof of the cause. Mono may retain the existing video mode and
therefore produce no video-confirmation file.

The exact image reached the main menu in both mono and 720p frame-packed in
RPCS3. Native images and the expected checkpoints were verified, with all
39 scoped checks passing per run. This does not establish hardware boot,
hardware 3D, New Game completion or hardware FPS.

Size: **26,614,368 bytes**. SHA-256:
`78cef54adca23bf5d49f4b0af5d7a64df456ee20a6da2d00fe8a64bdda0638a9`.
Final package audit: `reports/input/wp1372-hardware-package.json`.

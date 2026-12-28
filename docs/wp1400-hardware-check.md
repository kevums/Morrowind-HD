# WP1400 v2.48 hardware update

Install `openmw-ps3-wp1400-v2.48-menu-focus-update.gnpdrm.pkg` over the existing
**OMWP00010** installation. Do not uninstall first. Game assets and saves are
excluded from the update, so the existing installation supplies them.

The package is in `artifacts/updates/wp1400-v2.48-menu-focus/`. It contains the
exact audited WP1400 executable, with no new native compilation. It includes
the menu focus correction and the preceding save-preview and explored-map
restoration fixes. The fresh pre-game profile **OPENMWPS3-W1400** starts in
gamepad/720p mono. Menu-first startup, conservative fog, disabled distant
terrain and disabled object paging are retained.

Test first in 720p mono: load an existing save, open pause, select Save, close
and reopen pause, then use Down to select Load and Up to return to Save.
Check that the highlighted option is the one Cross activates. Check ordinary
save/reload, preview images and explored-map retention as well.

The WP1400 host controller tests and native build passed. Its RPCS3 menu test
was interrupted by the user during startup, before controller input. Runtime
menu acceptance and physical PS3 compatibility remain unverified. The update
does **not** establish a fix for the reported New Game or stereo freezes.
Map presentation is also still under development. No new FPS claim is made.

Relevant logs retain these names:

- Startup/handoff: `/dev_hdd0/tmp/openmw_ps3_w1400_*.txt`.
- New Game: `/dev_hdd0/tmp/openmw_ps3_w1375_new_game_trace.txt`.
- GPU progress: `/dev_hdd0/tmp/openmw_ps3_w1374_gpu_progress.txt`.
- RSX waits: `/dev_hdd0/tmp/openmw_ps3_w1372_rsx_wait_trace.txt`.
- Engine: `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`, if present.

Size: **26,632,128 bytes** (25.4 MiB). SHA-256:
`89161db4084110c79f7a97a51aabda6d0de6480ba082b3a5eb4868a7d9ee9e40`.
The package audit is `reports/input/wp1400-hardware-package.json`.

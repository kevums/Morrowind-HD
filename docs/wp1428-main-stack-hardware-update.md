# WP1428 v2.59 hardware test

This update explicitly gives the main thread a 1 MiB stack. WP1427 received only
64 KiB on physical hardware and stopped in collision setup before the intro
movie began. The update targets that discrepancy; physical success still needs
confirmation.

Install the WP1428 v2.59 `.gnpdrm.pkg` over the existing **OMWP00010** installation.
Keep the installed content and saves. Select **720p 2D and gamepad**, enter the
normal main menu, then select **New Game** once.

First check that loading proceeds through the intro to Jiub and the Name dialog.
If it does, continue character creation and enter the Census and Excise Office.
Report the furthest point reached and whether the controller remains responsive.

If it freezes, copy these files from `/dev_hdd0/tmp/` after restarting the console
and **before relaunching the game**:

- `openmw_ps3_w1428_bullet_sweep.txt`
- `openmw_ps3_w1412_startup_scripts.txt`
- `openmw_ps3_w1375_new_game_trace.txt`
- `openmw_ps3_w1402_cell_load_trace.txt`
- `openmw-wp1159.log`

The new Bullet trace also verifies the stack size actually granted by the console.
If it is absent, include the WP1428 entry/startup logs. Do not substitute older
logs for missing files.

The package retains the normal menu configuration and owner's existing intro
movie. It is a private update with no master files, BSAs, saves, or emulator
capture keys. Stereo and performance settings are unchanged. Package integrity
and the final checksum are recorded in `reports/input/wp1428-hardware-package.json`.

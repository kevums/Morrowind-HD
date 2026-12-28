# WP1427 v2.58 hardware test

This update investigates the physical New Game freeze inside Bullet's floor
collision sweep. It is a diagnostic build; a hardware fix is not established.

Install the WP1427 v2.58 `.gnpdrm.pkg` over the existing **OMWP00010** installation.
Keep the installed game content and saves. Use **720p mono and gamepad** for this
test, enter the normal main menu, then select **New Game** once. If it loads,
continue through the ship and into the Census and Excise Office.

After a freeze and restart, copy these files from `/dev_hdd0/tmp/` **before
launching the game again**:

- `openmw_ps3_w1427_bullet_sweep.txt` — new internal collision trace.
- `openmw_ps3_w1412_startup_scripts.txt` — surrounding script/placement trace.
- `openmw_ps3_w1402_cell_load_trace.txt` — interior loading and memory boundary.
- `openmw_ps3_w1375_new_game_trace.txt` — overall New Game stages.
- `openmw-wp1159.log` — engine log.

If the new Bullet file is absent, include the WP1427 startup/entry logs too. A
missing new file is useful evidence; do not replace it with an older run's log.

The update uses the existing installation identity and normal menu configuration.
It contains the owner's existing intro movie, so it is a private test package.
It does not include masters, archives, saves, or the emulator's capture keys.

The package audit and checksum will be recorded in
`reports/input/wp1427-hardware-package.json`. New Game on hardware, full character
creation, later interiors, performance and stereo all remain acceptance work.

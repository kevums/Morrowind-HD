# WP1306 v2.36 - latest nearby-renderer hardware test

Install over the existing OMWP00010 installation. This 25.3 MiB engine update
preserves installed owner content and saves; it bundles no game data or test save.
The XMB title is OpenMW PS3 WP1306 Nearby Hardware Test, version 02.36.

1. Launch and wait at the main menu for 30 seconds. It starts with a fresh 720p
   mono/gamepad profile and does not automatically load a save or start New Game.
2. Use D-pad to select Options, Cross to open it, and Circle to return.
3. Then choose Load for an existing save or New Game manually. Morrowind,
   Tribunal and Bloodmoon are registered. Viewing distance is 4096 with standard
   fog; distant terrain and object paging are disabled for this nearby test.
4. Report menu/input behavior, world loading, terrain/water visibility and any
   crash. The hardware controller-timeout/reconnect failure remains a separate
   open issue; this package has not been physically verified to fix it.

The owner has now confirmed that WP1292 v2.35 boots on hardware and controls work
until the controller times out; reconnecting after that timeout does not recover
input. WP1306 passed menu navigation and Options confirmation both before and
after a six-second virtual-controller disconnect in RPCS3. That does not
reproduce or certify the physical timeout case. No SDL reconnect code was changed.

This build contains the latest terrain lighting and texture-pair lifetime fixes.
The subsequent WP1307 coast run passed all 16 sampled terrain frames, including
the first, with no skipped draws. Its captured image contains a horizontal band
that still needs diagnosis; full visual rendering is not accepted. The menu check
alone does not validate world rendering. No hardware FPS or complete gameplay claim.

On a boot failure, return files matching both patterns:
/dev_hdd0/tmp/openmw_ps3_w1306*.txt
/dev_hdd0/tmp/openmw_ps3_wp1306*.txt

Package SHA-256:
5807430a58a5efe0c704ff42bf9f6111b110df3da1e083e5403f191e16ab74d5
EBOOT SHA-256:
73f595ce809e28c80ee632cfa46f3f459fc1d2867e4fb1226f1befcc6032af04

The older WP1292 v2.35 package remains available unchanged for comparison:
artifacts/updates/wp1292-v2.35-menu-upgrade-isolation-save-safe/openmw-ps3-wp1292-v2.35-menu-upgrade-isolation-save-safe-update.gnpdrm.pkg
SHA-256: 3c3b9fcf22ee3aba38709cf51fae91d327274983a4dbf823f612f3e060edf717
It only registers Morrowind for boot isolation. It is already installed/tested
on the owner's machine, so there is no need to reinstall it before v2.36.

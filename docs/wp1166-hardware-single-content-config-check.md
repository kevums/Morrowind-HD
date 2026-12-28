# WP1166 v1.97 physical single-player check

Install the WP1166 v1.97 update over title `OMWP00010` and launch it once.
This package does not contain Bethesda game data; it uses the already
installed owner content. It does include all four owner-provided XMB assets.

This update intentionally overwrites
`USRDIR/config/openmw/openmw.cfg` with a clean managed override. The
installation config remains the sole owner of `Morrowind.esm`, repairing the
exact duplicate-content abort captured from WP1164.

Expected sequence:

1. OpenMW loading UI or main menu appears.
2. Choose **Load**, then the supplied **Autosave**.
3. Report whether `Unknown Shipwreck, Cabin` appears and whether the process
   remains running.

If the process returns to XMB, do not repeatedly relaunch it. Return these two
files:

- `/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`
- `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`

Do not test TES3MP in this iteration.

## Physical result

The physical console reached the normal OpenMW main menu with working title
audio. New Game reached the `Imperial Prison Ship` interior load but displayed
a magenta loading image and did not complete. Load reached the gameplay/input
loop and accepted controller activity before a captured MyGUI native packet
status-9 (`BackendRejected`) exception.

This package is retained as the physical menu/gameplay baseline. Correctly
rendered in-game geometry, stable single-player gameplay, performance, and
TES3MP remain unproved.

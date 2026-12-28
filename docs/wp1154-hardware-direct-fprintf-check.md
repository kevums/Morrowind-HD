# WP1154 v1.91 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1154-v1.91-direct-fprintf-trace-hardware/openmw-ps3-wp1154-v1.91-direct-fprintf-trace-hardware-update.gnpdrm.pkg`

SHA256:

`2a6055046ae31391118b5f419ac26a514cb8a121fc3073fd9c94fa698aafc58a`

This is the only package in this iteration. It contains the EBOOT, OpenMW runtime
files, configuration, fixture save, and all four files from the workspace `ICONS`
directory. It does not duplicate the already-installed Bethesda game data. TES3MP
is not compiled into this image.

## Important trace rule

Do not delete, rename, or move any existing file in `/dev_hdd0/tmp` before this
test. This build writes directly into two filenames already known to survive on
the physical console.

## Test

1. Install v1.91.
2. Launch `OpenMW PS3 WP1154 DIRECT TRACE`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## If it returns to XMB

Copy both existing files from `/dev_hdd0/tmp` without deleting them first:

- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp1143_installed_runtime_root.txt`

Current WP1153 records use `build=1153`. Either file should identify the last
completed engine boundary. A file that still says an older build is stale evidence
and should be reported as such rather than treated as a current trace.

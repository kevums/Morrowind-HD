# WP1152 v1.90 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1152-v1.90-dual-existing-stdio-trace-hardware/openmw-ps3-wp1152-v1.90-dual-existing-stdio-trace-hardware-update.gnpdrm.pkg`

SHA256:

`de5d357fba39090cf1798e28d4ba921697ddc907ba530cc4d8d5a131a5364d1b`

This is the only package in this iteration. It contains the EBOOT, OpenMW runtime
files, configuration, fixture save, and all four files from `ICONS`; it does not
duplicate the already-installed Bethesda game data. TES3MP is not in this image.

## Important trace rule

**Do not delete, rename, or move any existing file in `/dev_hdd0/tmp` before this
test.** This build deliberately writes through stdio into two filenames already
proven to survive on the physical console.

## Test

1. Install v1.90.
2. Launch `OpenMW PS3 WP1152 STDIO TRACE`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## If it returns to XMB

Copy both existing files from `/dev_hdd0/tmp` without deleting them first:

- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp1143_installed_runtime_root.txt`

Current records say `build=1151`. Both files should contain the same engine,
option-parsing, settings, and caught-exception records. Either surviving copy is
enough to identify the next code fix.

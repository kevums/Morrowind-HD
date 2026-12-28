# WP1150 v1.89 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1150-v1.89-durable-engine-trace-hardware/openmw-ps3-wp1150-v1.89-durable-engine-trace-hardware-update.gnpdrm.pkg`

SHA256:

`af478a55d45c272c4bed51b6404a8ae298c47db446bae7955c527fb7ea00f2db`

This is the only package in this iteration. It contains the EBOOT, OpenMW runtime
files, configuration, fixture save, and all four files from `ICONS`; it does not
duplicate the already-installed Bethesda game data. TES3MP is not in this image.

## Important trace rule

**Do not delete, rename, or move any existing file in `/dev_hdd0/tmp` before this
test.** WP1148 proved that existing filenames survive and update reliably, while
new or previously deleted diagnostic filenames may disappear after the XMB exit.

## Test

1. Install v1.89.
2. Launch `OpenMW PS3 WP1150 DURABLE TRACE`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## If it returns to XMB

Copy this existing file from `/dev_hdd0/tmp` without deleting it first:

- `openmw_ps3_wp942_engine_trace.txt`

It should start with `schema=2 build=1149` and now contains fsynced engine,
option-parsing, settings, and caught-exception records in one place. The broader
existing RSX/SDL traces may be copied too, but this one file is the required result.

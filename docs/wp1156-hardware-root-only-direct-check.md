# WP1156 v1.92 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1156-v1.92-root-only-direct-trace-hardware/openmw-ps3-wp1156-v1.92-root-only-direct-trace-hardware-update.gnpdrm.pkg`

SHA256:

`fd1847e21d5b68aa0a1ce3c4efe2d3231c23ef86c55b60906084ff89a0af8ca3`

This single-player package contains the EBOOT, OpenMW runtime files, configuration,
fixture save, and all four workspace `ICONS` assets. It uses the already-installed
Bethesda data and does not contain TES3MP.

## Test

1. Install v1.92.
2. Launch `OpenMW PS3 WP1156 ROOT TRACE`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## If it returns to XMB

Copy only this file from `/dev_hdd0/tmp`:

- `openmw_ps3_wp1143_installed_runtime_root.txt`

Current records use `schema=6 build=1155`. The wp942 filename has been removed
from the executable and is no longer part of this diagnostic route.

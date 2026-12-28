# WP1148 v1.88 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1148-v1.88-recycled-traces-c-settings-reader-hardware/openmw-ps3-wp1148-v1.88-recycled-traces-c-settings-reader-hardware-update.gnpdrm.pkg`

SHA256:

`cd0b752385fb232f5b4a06723ebfdc4dd8fb189d41a229933af29e272e702b36`

This is the only package in this iteration. It contains the EBOOT, OpenMW runtime
files, configuration, fixture save, and all four files from `ICONS`; it does not
duplicate the already-installed Bethesda game data. TES3MP is not in this image.

## Test

1. Install v1.88.
2. Launch `OpenMW PS3 WP1148 C SETTINGS`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## Logs if it returns to XMB

Copy these from `/dev_hdd0/tmp` when present. Several deliberately reuse old
filenames. Current entry, runtime-root, and combined traces say
`schema=2 build=1147`; current parse and exception traces say `variant=1147`:

- `openmw_ps3_wp470_entry.txt`
- `openmw_ps3_wp1143_installed_runtime_root.txt`
- `openmw_ps3_wp951_parse_options_trace.txt`
- `openmw_ps3_wp665_combined_load.txt`
- `openmw_ps3_wp951_exception.txt`
- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp944_engine_constructor_trace.txt`
- `openmw_ps3_wp946_sdl_initialization_trace.txt`
- `openmw_ps3_wp948_sdl_video_trace.txt`
- `openmw_ps3_wp625_handoff_trace.txt`

The absence of `openmw_ps3_wp951_exception.txt` after removing the old copy before
launch is useful evidence too.

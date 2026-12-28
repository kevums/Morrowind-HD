# WP1146 v1.87 physical PS3 check

Install this update over the existing `OMWP00010` owner-content installation:

`artifacts/updates/wp1146-v1.87-direct-installed-settings-hardware/openmw-ps3-wp1146-v1.87-direct-installed-settings-hardware-update.gnpdrm.pkg`

SHA256:

`59fddff2e49662e060a92a4c024b8280bd138c714a30f8fe94a02264deb89f85`

This is the only package in this iteration. It contains the EBOOT, OpenMW runtime
files, configuration, fixture save, and all four files from `ICONS`; it does not
duplicate the already-installed Bethesda game data. TES3MP is not in this image.

## Test

1. Install v1.87.
2. Launch `OpenMW PS3 WP1146 DIRECT SETTINGS`.
3. Wait up to two minutes for the authentic OpenMW title menu.
4. If the menu appears, choose **Load**, then load **Autosave**.
5. Report the furthest visible result: title menu, loading screen, shipwreck cabin,
   black screen, freeze, or return to XMB.

## Logs if it returns to XMB

Copy these from `/dev_hdd0/tmp` when present:

- `openmw_ps3_wp1143_installed_runtime_root.txt`
- `openmw_ps3_wp1145_parse_options_trace.txt`
- `openmw_ps3_wp1145_defaults_settings_trace.txt`
- `openmw_ps3_wp1145_settings_path.txt`
- `openmw_ps3_wp1145_exception.txt`
- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp944_engine_constructor_trace.txt`
- `openmw_ps3_wp946_sdl_initialization_trace.txt`
- `openmw_ps3_wp948_sdl_video_trace.txt`
- `openmw_ps3_wp625_handoff_trace.txt`

The absence of `openmw_ps3_wp1145_exception.txt` is useful evidence too.

# WP1142 physical current-renderer native-menu Load check

Install and run only this package:

`artifacts/updates/wp1142-v1.85-current-native-menu-load-hardware/openmw-ps3-wp1142-v1.85-current-native-menu-load-hardware-update.gnpdrm.pkg`

SHA256:
`ceb759419d36dac26c6bfd12c3ebb743f5ac0970b2c80487455f25a0031c2af5`

This is an update for title `OMWP00010`, version `01.85`, and requires the already-installed WP620 owner-content supplement. It contains the four owner-provided files from `F:\DEV\OpenMW PS3\ICONS`, the 16,347-byte WP1142 save fixture, and no Bethesda game-data files.

If the WP620 owner-content supplement may have been lost during the HDD work, install this existing package first:

`artifacts/owned-content/wp620-owned-goty-hardware-supplement/openmw-ps3-wp620-owned-goty-hardware-supplement.gnpdrm.pkg`

WP620 SHA256:
`e5decc9f88669dd62065d1a314908fa7adc7c0b8f5090490728b5f6a70a719d0`

Then install v1.85. Both packages use title `OMWP00010`, so v1.85 updates the WP620 installation. If WP620 is already installed, do not reinstall it; install only v1.85. This test exercises the complete current base-Morrowind data/engine combination. WP620 also stores the Tribunal and Bloodmoon files, but v1.85 intentionally registers only `Morrowind.esm` while the base single-player path is stabilized.

## Exact test

1. Install the package and launch OpenMW PS3.
2. Wait for the authentic Morrowind title screen. The blue PS3 selector must not appear.
3. Choose **Load**. If a save list opens, choose **Autosave** and confirm it.
4. The expected loaded cell is `Unknown Shipwreck, Cabin`. Stop once recognizable cabin geometry is visible; do not continue into a long play session.
5. Do not launch a TES3MP package afterward.

Report the furthest boundary reached: returned to XMB before menu, black/grey while still running, authentic menu visible, Autosave list visible, load began, cabin geometry visible, freeze, or another exact result. A phone photo of the furthest visible screen is useful.

If the app returns to XMB or stalls, copy every newly written file below that is present in `/dev_hdd0/tmp`:

- `openmw_ps3_wp470_entry.txt`
- `openmw_ps3_wp475_rsx_sink.txt`
- `openmw_ps3_wp480_frame_lifecycle.txt`
- `openmw_ps3_wp495_pregame_handoff.txt`
- `openmw_ps3_wp530_startup_trace.txt`
- `openmw_ps3_wp625_handoff_trace.txt`
- `openmw_ps3_wp665_combined_load.txt`
- `openmw_ps3_wp936_rsx_init_trace.txt`
- `openmw_ps3_wp938_video_transition_trace.txt`
- `openmw_ps3_wp940_video_confirmation_trace.txt`
- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp944_engine_constructor_trace.txt`
- `openmw_ps3_wp946_sdl_initialization_trace.txt`
- `openmw_ps3_wp948_sdl_video_trace.txt`
- `openmw_ps3_wp954_defaults_settings_trace.txt`
- `openmw_ps3_wp954_parse_options_trace.txt`
- `openmw_ps3_wp954_exception.txt`
- `openmw-wp954.log`

Use timestamps to distinguish this run from older files. The exact EBOOT passed the native-menu Load gate in RPCS3, but that is implementation evidence only and does not predict the physical result.

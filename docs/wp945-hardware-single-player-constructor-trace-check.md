# WP945 physical single-player constructor check

Install only this update over the existing `OMWP00010` installation:

`artifacts/updates/wp945-v1.78-single-player-engine-constructor-trace/openmw-ps3-wp945-v1.78-single-player-engine-constructor-trace-update.gnpdrm.pkg`

It requires the installed WP620 owner-content tree and contains no Bethesda
game data. It selects DualShock 3, single-player, 720p60, presentation filter
OFF, and `Unknown Shipwreck, Cabin`. All four owner-provided files from
`../ICONS` are included.

Launch `OpenMW PS3 WP945 SP SDL INIT TRACE`, select Start Game once, and allow
up to 60 seconds. Report whether the cabin becomes visible or the application
returns to XMB.

After either result, copy these files from `/dev_hdd0/tmp` when present:

- `openmw_ps3_wp944_engine_constructor_trace.txt`
- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp625_handoff_trace.txt`
- `openmw_ps3_wp530_startup_trace.txt`
- `openmw_ps3_wp936_rsx_init_trace.txt`
- `openmw_ps3_wp938_video_transition_trace.txt`
- `openmw_ps3_wp940_video_confirmation_trace.txt`

Do not test TES3MP in this iteration. It remains a separate physical gate.

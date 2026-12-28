# WP943 physical single-player engine-entry check

Install only this update over the existing `OMWP00010` installation:

`artifacts/updates/wp943-v1.77-single-player-engine-entry-trace/openmw-ps3-wp943-v1.77-single-player-engine-entry-trace-update.gnpdrm.pkg`

It requires the already installed WP620 owner-content tree. It contains no
Bethesda game data. It automatically selects DualShock 3, single-player,
720p60, and presentation filter OFF, then targets `Unknown Shipwreck, Cabin`.
All four owner-provided XMB media files from `../ICONS` are included.

Launch `OpenMW PS3 WP943 SP ENGINE TRACE`, select Start Game once, and allow up
to 60 seconds. Report whether the cabin becomes visible or the application
returns to XMB.

After either result, copy these files from `/dev_hdd0/tmp` when present:

- `openmw_ps3_wp942_engine_trace.txt`
- `openmw_ps3_wp625_handoff_trace.txt`
- `openmw_ps3_wp530_startup_trace.txt`
- `openmw_ps3_wp936_rsx_init_trace.txt`
- `openmw_ps3_wp938_video_transition_trace.txt`
- `openmw_ps3_wp940_video_confirmation_trace.txt`

Do not test the TES3MP package for this iteration. Its physical gate remains a
separate open result even though it shares the engine, RSX, input, display,
and content implementation.

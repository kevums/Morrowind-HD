# WP941 physical single-player video-confirmation check

Install and test only this update package:

`artifacts/updates/wp941-v1.76-single-player-video-confirmation/openmw-ps3-wp941-v1.76-single-player-video-confirmation-update.gnpdrm.pkg`

SHA-256:
`626626ab662529191200946a126b408fe03bfcca40a9e637520ed5460aee170e`

The package requires the already-installed WP620 owner-content tree. It
contains no Bethesda game data. It includes all four owner-provided XMB media
files from `ICONS`, selects DualShock 3, single-player, 720p60, and filter OFF,
then starts `Unknown Shipwreck, Cabin`.

Launch it once and press Start Game. Report exactly what remains on screen or
whether it returns to XMB. A visible cabin is the expected result, but this is
not claimed until observed on the physical console.

If it returns to XMB, copy these files before another launch:

- `/dev_hdd0/tmp/openmw_ps3_wp940_video_confirmation_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`

Do not test WP935 TES3MP in this iteration. Its physical gate remains separate
and untested; this package isolates the shared engine/display path first.

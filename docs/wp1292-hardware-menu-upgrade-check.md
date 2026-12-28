# WP1292 v2.35 — menu upgrade check

Install the engine update over the existing OMWP00010 installation. Keep the
installed owner content and saves. No cleanup of old diagnostic files is needed.

Package:
`artifacts/updates/wp1292-v2.35-menu-upgrade-isolation-save-safe/openmw-ps3-wp1292-v2.35-menu-upgrade-isolation-save-safe-update.gnpdrm.pkg`

SHA-256:
`3c3b9fcf22ee3aba38709cf51fae91d327274983a4dbf823f612f3e060edf717`

The XMB title is **OpenMW PS3 WP1292 Menu Upgrade Isolation**, version 02.35.
It uses a fresh 720p mono/gamepad profile and should reach the OpenMW main menu.
Leave it there for 30 seconds and report whether the menu appears and title
music plays. This package does not test the cursor, stereo or expansion play.

If it freezes or exits, return every file matching both patterns:

```text
/dev_hdd0/tmp/openmw_ps3_w1292*.txt
/dev_hdd0/tmp/openmw_ps3_wp1292*.txt
```

Expected paths (missing files are useful evidence too):

```text
/dev_hdd0/tmp/openmw_ps3_w1292_entry.txt
/dev_hdd0/tmp/openmw_ps3_w1292_startup_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_handoff_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_engine_constructor_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_sdl_initialization_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_combined_load.txt
/dev_hdd0/tmp/openmw_ps3_wp1292_installed_runtime_root.txt
/dev_hdd0/tmp/openmw_ps3_w1292_rsx_sink.txt
/dev_hdd0/tmp/openmw_ps3_w1292_frame_lifecycle.txt
/dev_hdd0/tmp/openmw_ps3_w1292_pregame_handoff.txt
/dev_hdd0/tmp/openmw_ps3_w1292_rsx_init_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_video_transition_trace.txt
/dev_hdd0/tmp/openmw_ps3_w1292_video_confirmation_trace.txt
```

RPCS3 reaches the main menu with the exact packaged EBOOT even when legacy
automation files are present. This rules out those files re-enabling the
chargen test in WP1292. It does not establish the cause of the physical freeze.

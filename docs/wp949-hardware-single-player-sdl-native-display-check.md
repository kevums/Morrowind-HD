# WP949 physical single-player SDL native-display check

Install and run only this package:

`artifacts/updates/wp949-v1.80-single-player-sdl-native-display/openmw-ps3-wp949-v1.80-single-player-sdl-native-display-update.gnpdrm.pkg`

SHA256:
`2b17a0ccbd82557d0614d76dacc04c753ec5a8d2c75769158e1331a1057fe5b5`

It is an update for title `OMWP00010`, version `01.80`. It requires the
already-installed WP620 owner-content supplement. There is no base package and
no TES3MP variant to test in this iteration.

The package contains all four owner-provided branding assets: `ICON0.PNG`,
`ICON1.PAM`, `PIC1.PNG`, and `SND0.AT3`. It contains no Bethesda game data.

The package auto-selects DualShock 3, Single Player, 720p60, and presentation
filter OFF. Select **Start Game** once. The intended scene is `Unknown
Shipwreck, Cabin`.

Report exactly what happens: cabin/world visible, black screen while the app
stays open, freeze, or return to XMB. If it returns to XMB, the essential new
file to copy from `/dev_hdd0/tmp` is:

- `openmw_ps3_wp948_sdl_video_trace.txt`

Also copy `openmw_ps3_wp946_sdl_initialization_trace.txt` if present. The new
VIDEO trace has 31 stages and is sufficient to localize any remaining exit
inside SDL's physical VIDEO path. RPCS3 passed this exact EBOOT but is not
physical-PS3 proof.

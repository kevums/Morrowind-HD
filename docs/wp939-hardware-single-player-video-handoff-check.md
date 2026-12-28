# WP939 physical PS3 single-player video handoff check

WP939 is the only package needed for this hardware iteration. It addresses the
exact WP937 physical failure: the engine no longer reconfigures or re-registers
the already-live adopted 720p display when the requested mode is identical.
WP935 TES3MP was not tested and should remain untested for this iteration.

Leave the installed WP620 owner-only GOTY content supplement in place. WP939 is
an update for the same `OMWP00010` title, contains no Bethesda game data, and
includes all four owner-supplied XMB media files from `ICONS`.

## Install

Install only:

`artifacts/updates/wp939-v1.75-single-player-video-handoff/openmw-ps3-wp939-v1.75-single-player-video-handoff-update.gnpdrm.pkg`

- XMB title: `OpenMW PS3 WP939 SP VIDEO HANDOFF`
- version: `01.75`
- bytes: `26,605,888`
- SHA-256: `2fa6625d1251e1bd044e8ad39bc6c75d7ed30ce0f6fdcc0d378e89d6ac347d69`
- automatic session: single-player
- automatic input/display/filter: DualShock 3, 720p60, filter OFF
- expected scene after Start Game: textured `Unknown Shipwreck, Cabin`

Before the first launch, remove stale copies of the `/dev_hdd0/tmp` files below
if convenient. Launch once and do not press buttons until a stable scene, black
screen, freeze, or XMB return is clear. Do not launch a TES3MP package afterward.

If cabin geometry appears, report whether doors/walls, HUD, and crosshair are
visible and stable. Then briefly test left-stick movement, right-stick look,
and door activation. A photo or short video is useful but optional.

## Logs if it returns to XMB, freezes, or stays black

Preserve the first-run files before relaunching. Return every file that exists:

- `/dev_hdd0/tmp/openmw_ps3_wp938_video_transition_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_draw.txt`
- `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`

The WP938 trace is decisive for this iteration. The expected identical-mode
sequence ends with `phase=retained_adopted result=0` and
`reused_adopted=1`. If that completes but a later RSX stage fails, the WP936
trace identifies the next boundary. One launch is sufficient before analysis.

## Evidence boundary

The exact EBOOT and config passed RPCS3 with retained adopted video state, all
27 RSX stages complete, all three GOTY masters loaded, cabin activation,
native-world presentation, and a nonblack 1280x720 readback. The final package
differs only by its validated SFO and four XMB media files. This is
implementation evidence, not physical proof. Single-player and TES3MP remain
separate physical start-to-visible-world gates.

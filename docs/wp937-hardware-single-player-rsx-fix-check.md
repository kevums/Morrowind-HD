# WP937 physical PS3 single-player RSX initialization check

WP937 is the only package requested for this hardware iteration. It repairs the
mono RSX initialization path that returned WP934 to XMB and adds a durable
substage trace. WP935 TES3MP was not tested and should remain untested until the
shared single-player path is observed on physical hardware.

Leave the already installed WP620 owner-only GOTY content supplement in place.
WP937 is an update for the same `OMWP00010` title and contains no Bethesda game
data. It includes the four owner-supplied XMB media files from `ICONS`.

## Install

Install only:

`artifacts/updates/wp937-v1.74-single-player-rsx-fix/openmw-ps3-wp937-v1.74-single-player-rsx-fix-update.gnpdrm.pkg`

- XMB title: `OpenMW PS3 WP937 SP RSX FIX`
- version: `01.74`
- bytes: `26,607,808`
- SHA-256: `d96261ca39bf3275823320eb08e5c84cb2d211dc885c9cf59871864c87d161e8`
- automatic session: single-player
- automatic input/display/filter: DualShock 3, 720p60, filter OFF
- expected scene after Start Game: textured `Unknown Shipwreck, Cabin`

Before the first launch, remove stale copies of the `/dev_hdd0/tmp` files listed
below if convenient. Launch once and do not press buttons until a stable scene,
black screen, freeze, or XMB return is clear. Do not launch WP935 afterward.

If cabin geometry appears, report whether doors/walls, HUD, and crosshair are
visible and stable. Then briefly test left-stick movement, right-stick look,
and door activation. A photo or short video is useful but optional.

## Logs if it returns to XMB or remains black

Preserve the first-run files before relaunching. The most important new file is:

- `/dev_hdd0/tmp/openmw_ps3_wp936_rsx_init_trace.txt`

Also return these when present:

- `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_draw.txt`
- `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`

The WP936 trace records the exact first failing RSX substage. If it ends with
`stage=initialize phase=complete value=1`, initialization passed and the other
handoff/engine logs become the next boundary. If it ends with a substage
`value=0`, no repeated hardware launch is needed before analysis.

## Evidence boundary

The exact EBOOT and config passed RPCS3 with all three GOTY masters loaded,
successful RSX initialization, cabin cell activation, native-world
presentation, and a nonblack 1280x720 readback. The final package differs only
by the validated SFO and four XMB media files. That is implementation evidence,
not physical proof. Single-player and TES3MP remain independent open physical
start-to-visible-world gates.

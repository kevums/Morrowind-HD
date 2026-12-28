# WP934/WP935 physical PS3 cabin checks

> Historical handoff status, updated 2026-08-23: Kevin tested WP934
> single-player. Pregame completed, but Start Game returned to XMB before
> engine entry because native RSX device initialization returned false. WP935
> TES3MP was **not tested**. Do not infer a WP935 physical failure from the
> WP934 result, and do not run either old package for the current follow-up;
> use the newer WP937 single-player RSX-fix handoff instead.

These are the current physical-PS3 tests derived from the repaired WP932/WP933
runtime that displayed the textured `Unknown Shipwreck, Cabin` scene in RPCS3.
They supersede WP891 for this test. WP891 is the older generated-triangle
diagnostic and should not be installed for these cabin checks.

Both updates use title ID `OMWP00010`, the existing installed WP620 owner-only
GOTY content, DualShock 3, 720p60, and presentation filter OFF. They contain no
`.esm`, `.bsa`, or other game-data files. They do include Kevin's four supplied
XMB media files and are private, non-distributable test packages.

## Required install order

Test **single-player first**, then TES3MP. WP934 is version 01.72 and WP935 is
version 01.73, so this order avoids a downgrade after WP935 is installed.

Leave the already installed WP620 owner-content supplement in place. Do not
reinstall it between these two updates. Both packages install over the same
`OMWP00010` title.

### 1. WP934 single-player cabin

Install:

`artifacts/updates/wp934-v1.72-single-player-cabin/openmw-ps3-wp934-v1.72-single-player-cabin-update.gnpdrm.pkg`

- package bytes: `26,605,872`
- package SHA-256:
  `f342a1a68667ea84082655a4d4ba92ce7d185417ff872095210ca1ad8ad6a238`
- XMB title: `OpenMW PS3 WP934 SP CABIN`
- version: `01.72`
- automatic session: single-player

Launch once from XMB and do not press buttons until a stable scene, persistent
black screen, or return to XMB is clear. Expected success is the textured
wooden interior of `Unknown Shipwreck, Cabin`, with the HUD and crosshair. Once
it is stable, briefly check left-stick movement, right-stick look, and whether
the door tooltip/activation responds. Report visibility and controls separately.

### 2. WP935 TES3MP cabin

Keep the PC server running, then install:

`artifacts/updates/wp935-v1.73-tes3mp-cabin/openmw-ps3-wp935-v1.73-tes3mp-cabin-update.gnpdrm.pkg`

- package bytes: `26,605,744`
- package SHA-256:
  `7be914801bce54803986e87ecf6d9766ff34faabdcc1e7365c8f24311af75b60`
- XMB title: `OpenMW PS3 WP935 MP CABIN`
- version: `01.73`
- automatic session: TES3MP
- server: `192.168.7.5:25565` UDP

Launch once from XMB without pressing buttons. Expected success is the same
textured shipwreck cabin after the TES3MP session handoff. Report cabin
visibility separately from evidence that the network session connected. A
visible local cabin does not by itself prove a remote actor.

## What to return

For each package, report:

1. The exact XMB title/version shown.
2. Whether textured cabin geometry appeared; note doors, walls, HUD, and any
   missing or corrupt surfaces.
3. Whether the image remained stable, froze, returned to XMB, or went black.
4. Whether movement/look/activation worked after the first stable image.
5. A photo or short video if practical.

If file retrieval is convenient, preserve these before the next install:

- `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_readback.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_draw.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp800_native_world_frame.ppm`
- `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`, if present

Remove stale copies of the `/dev_hdd0/tmp` files before each launch so the two
results cannot be confused. Do not repeatedly relaunch after a black/XMB
failure; preserve the first-run files first.

## Evidence boundary

Both runtime/config stages passed RPCS3 static-interpreter session, owner-GOTY,
native-world presentation, and 300-second stability gates with zero fatal and
zero `ENOMEM` lines. Package inventories were independently verified. This is
not physical proof. WP934 subsequently returned to XMB on physical hardware at
the RSX-device initialization boundary. WP935 was not run. Single-player and
TES3MP remain separate physical gates.

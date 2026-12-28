# WP-310 physical Eye/Move check

Run this only after the WP-400 v0.51 frame-packed display check. The Move probe
uses the same rolling-update title ID and will replace the currently installed
probe application.

## Equipment

- A regular PS3 with homebrew package installation available.
- A PlayStation Eye connected directly to a console USB port.
- Two paired PlayStation Move Motion Controllers for the dual-Move gate.
- One paired PlayStation Move Navigation Controller for its discovery check.

## Package

Install:

`artifacts/updates/wp310-v0.53-move-capability/openmw-ps3-wp310-v0.53-move-capability-update.gnpdrm.pkg`

Expected SHA-256:

`01ba2f72cf72aebe57aec1fa82a7a09d93c4c770476bebbeed7325358089b2b6`

## Procedure

1. Pair both Motion Controllers and the Navigation Controller to the PS3 in
   the normal system UI.
2. Connect the Eye directly, place it level, and provide even room lighting.
3. Start `OpenMW PS3 Move Probe`.
4. Point both illuminated spheres toward the Eye and keep them visible while
   the probe runs. Calibration and hue selection advance automatically.
5. The current probe has no rendered UI. A blank screen for several seconds is
   expected; it exits after at most about three seconds once native setup has
   succeeded, or immediately when setup is unavailable.
6. Retrieve `/dev_hdd0/tmp/openmw_ps3_wp310_move.txt` using the console file
   manager or FTP and send that file back with whether both spheres lit.

## Required success evidence

- `start_status=0`
- `last_native=0`
- `camera_frames` and `gem_updates` greater than zero
- `ready_samples` greater than zero for each calibrated controller over time
- `optical_samples` greater than zero
- `routed` greater than zero after both controllers are ready
- `nav_pad_samples` greater than zero with the Navigation Controller paired
- clean return to the XMB

`external_port_samples` is diagnostic only and is not accepted as proof that
the separate Navigation Controller was discovered.

If the application hangs, the display remains black after it should have
returned, or the system does not respond to the PS button, stop the run and
report that behavior rather than repeatedly relaunching it.

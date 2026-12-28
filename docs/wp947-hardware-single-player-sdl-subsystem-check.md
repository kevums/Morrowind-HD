# WP947 physical single-player SDL subsystem check

Install and run only this package:

`artifacts/updates/wp947-v1.79-single-player-sdl-subsystem-trace/openmw-ps3-wp947-v1.79-single-player-sdl-subsystem-trace-update.gnpdrm.pkg`

SHA256:
`41288126a048e4cc90127b27495a935a8c1fc5eee3f7be0ed8c02988b62b4ffc`

It is an update for title `OMWP00010`, version `01.79`. It requires the
already-installed WP620 owner-content supplement. There is no base package
and no TES3MP variant to test in this iteration.

The package auto-selects DualShock 3, Single Player, 720p60, and presentation
filter OFF. Select **Start Game** once. The intended scene is `Unknown
Shipwreck, Cabin`.

Report exactly what happens: cabin/world visible, black screen while the app
stays open, freeze, or return to XMB. If it returns to XMB, copy these files
from `/dev_hdd0/tmp`:

- `openmw_ps3_wp946_sdl_initialization_trace.txt` — essential new trace;
- `openmw_ps3_wp944_engine_constructor_trace.txt`;
- `openmw_ps3_wp942_engine_trace.txt`.

The new trace is enough to distinguish a nonreturn inside video/events,
joystick, game-controller, or sensor initialization. RPCS3 passed this exact
EBOOT but is not physical-PS3 proof.

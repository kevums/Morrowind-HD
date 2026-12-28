# WP-891 automatic filter-off visible-world hardware check

WP-891 v1.71 is the current physical-PS3 test for the first user-visible
in-game geometry. It is a self-contained automatic diagnostic: launch it once
from XMB and do not navigate the pre-game page or press `START GAME`.

The diagnostic automatically selects the DualShock 3 gameplay profile, TES3MP,
720p60, and presentation-filter OFF, then starts the generated world. This
removes raw controller input and optional filtering from the first scanout test.

The package contains no Bethesda or third-party content. It is not the full
GOTY game and not a playable release. No base package is required.

## Exact package

Install:

`artifacts/updates/wp891-v1.71-auto-filter-off-world/openmw-ps3-wp891-v1.71-auto-filter-off-world-update.gnpdrm.pkg`

- package bytes: `21,016,624`
- package SHA-256:
  `8f98a0402576ee7ea73ba93d25340f188679133923fdfc70d6b1970eb453a600`
- packaged EBOOT bytes: `18,587,200`
- packaged EBOOT SHA-256:
  `8d273d08f0dc98fa748dc3eb71c6422e2820e1cb5f9b7b7f2d1e6cdd8144ab7c`
- XMB title: `OpenMW PS3 WP891 WORLD AUTO`
- version: `01.71`
- title ID: `OMWP00010`
- TES3MP endpoint: `192.168.7.5:25565`

The raw package is verified as 361 files and 64 directories. Its only game or
mod-format file is the exact generated `OpenMWPS3Smoke.omwgame`; Morrowind,
Tribunal, and Bloodmoon are absent. The diagnostic stage and exact final-package
stage both pass RPCS3 with the generated interior active, one world draw, 116
geometry uploads, `presentation_filter=0`, and zero fatal lines.

## Preserve an existing installation

WP-891 uses the existing `OMWP00010` title ID and installs over that title. Back
up `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw` first if it contains an owner
configuration you care about. Temporarily move any owner `openmw.cfg` out of
that directory so it cannot add normal game content to this isolated run.
Restore the backup after evidence collection.

## One clean automatic run

1. Leave the TES3MP server running on the PC at `192.168.7.5:25565`, with UDP
   port 25565 allowed.
2. Remove only stale copies of these files:

   - `/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`

   The `wp790` marker name is intentionally retained for compatibility.
3. Install the exact WP-891 package last and verify its XMB title/version.
4. Launch it once from XMB. Do not press buttons. The pre-game page may appear
   briefly before the diagnostic selects TES3MP and starts automatically.
5. Wait for a stable world image, a return to XMB, or a persistent stall. Do not
   repeatedly relaunch after black/XMB.
6. Photograph anything visible. Expected geometry is one large upright
   RGB-vertex-colored triangle with a white texture, directly ahead in an
   otherwise empty interior.
7. Retrieve the five `/dev_hdd0/tmp` files above and
   `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log` if present.

The successful world marker is:

```text
OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=2 draws=1 mapped=1 submitted=1 geometry_uploads=1
```

The pre-game handoff must report `profile=0`, `presentation_filter=0`,
`display_profile=0`, and `session_mode=1`. A fresh world marker without visible
geometry would move the fault after hardware world submission into physical
presentation/scanout. Black/XMB without the marker would keep it earlier in
startup. Until the display result is reported, physical geometry remains
unproven.

# WP-790 physical PS3 legal-triangle presentation check

WP-790 is the first hardware package that contains the exact generated content
used by the passing RPCS3 native-world gate. It is a complete 359-file runtime
and diagnostic payload. No base package needs to be installed first. If
`OMWP00010` already exists, install WP-790 last over that title.

This package contains no Bethesda or third-party content. It does contain one
repository-generated OMWGAME, two geometry-free skeleton aliases, one
three-vertex NIF triangle, and one 2x2 DDS texture. It is a local research
diagnostic, not a release or a replacement for user-owned Morrowind data.

## Exact package

Install:

`artifacts/updates/wp790-v1.29-legal-triangle-hardware/openmw-ps3-wp790-v1.29-legal-triangle-hardware-update.gnpdrm.pkg`

- package bytes: `20,991,232`
- package SHA-256:
  `281b344054746aea186ca11b00113456583e9ce2c955ba59d0595d33a14ebcd8`
- exact packaged EBOOT bytes: `18,562,352`
- exact packaged EBOOT SHA-256:
  `0f9707f35bd03eaf4f3bb40405b9148112ee9afc0b1cad77ac17706905517230`
- XMB title: `OpenMW PS3 WP790 TRI HW`
- version: `01.29`
- TES3MP endpoint: `192.168.7.5:25565`

The decrypted raw package inventory was verified as 359 files and 64
directories. Every generated diagnostic input was checked by full-file hash.
The only packaged game/mod-format file is the exact 5,355-byte generated
`OpenMWPS3Smoke.omwgame`.

## Preserve existing owner configuration

The title ID remains `OMWP00010`. Before installing, back up any existing
`/dev_hdd0/game/OMWP00010/USRDIR/config/openmw` directory that matters to you.
In particular, an owner `openmw.cfg` can add normal Morrowind content to this
otherwise isolated test, and WP-790 supplies its own diagnostic `settings.cfg`.
Temporarily move an existing user `openmw.cfg` out of that directory for this
run. Restore the backup after the diagnostic is complete.

## One clean hardware run

1. Keep the official TES3MP server running on the PC at
   `192.168.7.5:25565` with UDP 25565 allowed.
2. Remove only stale copies of these diagnostic files:
   - `/dev_hdd0/tmp/openmw_ps3_wp790_native_world_active.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`
3. Install the exact WP-790 package and verify the XMB title and version above.
4. Launch it normally. In the pre-game page choose `TES3MP`, use the ordinary
   gamepad profile, leave the video filter off, and select `START GAME` once.
5. Wait for a stable world image, a return to XMB, or a clear stall. Photograph
   the screen if any world output appears. The generated object is a large
   upright RGB-vertex-colored triangle with a white texture, placed directly
   ahead in the otherwise empty diagnostic cell.
6. Retrieve the four `/dev_hdd0/tmp` files above plus
   `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log` if present.

The native-world marker must be exactly:

```text
OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=2 draws=1 mapped=1 submitted=1 geometry_uploads=1
```

The TES3MP marker should include:

```text
host=192.168.7.5 port=25565 active=1 connected=1 preinit=1 request=1 response=1 ack=0 status=ready
```

`ack=0` is expected at this startup boundary. The test does not yet require
post-load gameplay replication.

Do not repeatedly relaunch after a black screen or XMB return. One clean run
with fresh marker and trace files is the useful result. Restore the backed-up
owner configuration after collecting the evidence.

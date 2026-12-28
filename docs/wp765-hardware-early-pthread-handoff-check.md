# WP-765 physical PS3 early-pthread and handoff check

WP-765 is the physical-console validation package for the WP-760 fix. It
contains the exact EBOOT that passed the official TES3MP session gate, native
RSX setup, handoff stage 32, SDL device creation, and OpenMW 0.51.0 entry in
RPCS3. It is an engine-only rolling update and contains no Bethesda or mod
data.

## Install identity and order

Leave the existing WP-620 owner-only GOTY supplement installed. Do not
reinstall it. Install this engine update last over the same `OMWP00010` title:

`artifacts/updates/wp765-v1.21-early-pthread-init-hardware/openmw-ps3-wp765-v1.21-early-pthread-init-hardware-update.gnpdrm.pkg`

- package bytes: `20,983,184`
- package SHA-256:
  `d43aa8670ef89d5f86a47a177fa77ae2e7c1f71393d77c8b0440cb9d3b247f4b`
- exact packaged EBOOT bytes: `18,562,048`
- exact packaged EBOOT SHA-256:
  `2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c`

Before running, the XMB entry must read exactly
`OpenMW PS3 WP765 HW Check` and show version `01.21`. If it still says WP755,
WP745, or a generic game-shell title, stop: the corrected EBOOT is not the
installed executable.

## Phase A: isolated single-player handoff

No TES3MP server or endpoint edit is needed for this phase.

1. Remove only stale copies of
   `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt` and
   `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`.
2. Launch `OpenMW PS3 WP765 HW Check` from XMB.
3. In the pre-game page, set `SESSION` to `SINGLE PLAYER`, leave
   `VIDEO FILTER` at `OFF`, and use the normal gamepad profile.
4. Select `START GAME` once.
5. Wait until the title menu or world appears, the console returns to XMB, or
   progress clearly stops.
6. Retrieve both trace files if present and note the exact visible result.
   Also return the OpenMW log from
   `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log` if it exists.

The expected handoff trace ends with:

```text
OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=32 value=1
```

Decode either startup/handoff trace without editing it:

```powershell
python tools/analyze_wp625_handoff_trace.py `
  C:\path\to\openmw_ps3_wp530_startup_trace.txt --pretty
```

If stage 32 is one but OpenMW reports missing content, that is not an RSX
handoff failure. Verify that the WP-620 owner config still exists at
`/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.cfg` and return the log.

## Phase B: TES3MP handoff

Only run this after Phase A. Append the endpoint keys from
`config/tes3mp-openmw.cfg.example` to
`/dev_hdd0/game/OMWP00010/USRDIR/openmw/openmw.cfg`, replacing the example
host with the server PC's LAN address. Do not use `127.0.0.1` on hardware.

1. Start the official TES3MP 0.8.1 server with UDP 25565 allowed, data-file
   enforcement enabled, and master-server registration disabled.
2. Also remove a stale
   `/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt` if present.
3. Launch WP765, set `SESSION` to `TES3MP`, and select `START GAME` once.
4. Return the visible result, server console log, session marker, startup
   trace, handoff trace, and OpenMW log.

The session marker should report `active=1`, `connected=1`, `preinit=1`,
`request=1`, `response=1`, `ack=0`, and `status=ready`. `ack=0` is correct for
the stock server; the post-load gameplay acknowledgement occurs later.

Do not continue repeatedly launching after a black/XMB result. One clean
attempt with fresh traces is more useful than several appended attempts.

# WP-745 physical PS3 stock-server check

## Install identity

WP-745 is a rolling engine update for an existing `OMWP00010` installation.
It supersedes the earlier engine update; leave the already installed WP-620
owner-only GOTY supplement in place and do not reinstall it.

Install:

`artifacts/updates/wp745-v1.19-tes3mp-player-loaded-hardware/openmw-ps3-wp745-v1.19-tes3mp-player-loaded-hardware-update.gnpdrm.pkg`

- bytes: `20,978,080`
- SHA-256:
  `6472f23043b1d64e1cbcac9eae9bc7f71387f0f693e2791187c04edf66d8093b`
- packaged EBOOT SHA-256:
  `3417db9330e30666fc633d2558777a45a4f7366801289f908f4c0418359ddfcb`

Before testing, the XMB entry must read `OpenMW PS3 TES3MP WP745` and report
version `01.19`. The package contains the free engine/runtime only and does not
replace the installed user-owned content tree.

## Server and run

The packaged endpoint is `192.168.7.5:25565`, player `OpenMW PS3`, password
`blankpassword`. On that PC, launch the official TES3MP 0.8.1
`tes3mp-server.exe` with data-file enforcement enabled and master-server
registration disabled. Allow UDP port 25565 through the local firewall.

1. Remove only stale copies of these diagnostic files if present:
   `/dev_hdd0/tmp/openmw_ps3_wp705_tes3mp_session.txt`,
   `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`, and
   `/dev_hdd0/tmp/openmw_ps3_wp625_handoff_trace.txt`.
2. Launch the verified WP745 XMB entry.
3. Select `TES3MP` in the pre-game session menu, then select `START GAME` once.
4. Leave the server running until the title menu/world appears, the console
   returns to XMB, or progress clearly stops.
5. Return the server console log, visible result, and all three diagnostic
   files that exist.

The session marker should show connected, pre-init accepted, handshake request
and response, with `ack=0`; zero is correct because the stock server has no
separate handshake acknowledgement. If the console returns to XMB during the
known renderer handoff, the startup/handoff traces are still the useful result
even if the post-load session marker never appears.

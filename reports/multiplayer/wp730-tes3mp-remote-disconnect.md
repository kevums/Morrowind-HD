# WP-730 TES3MP remote-player disconnect cleanup

WP-730 closes the remote-player lifetime boundary that must precede actor
creation. At the pinned TES3MP 0.8.1 commit, `PacketDisconnect` is message ID
137, contains only the standard message-ID/GUID header, and uses the reliable
ordered system channel. The PS3 client now decodes that exact packet through
the retained session instead of treating it as an unrelated CrabNet event.

The gameplay bridge excludes the local session GUID, removes a departed peer's
coalesced identity/position/cell state, and queues the departed GUID for future
engine-actor cleanup. The fixed disconnect queue has the same 32-player bound
as the remote-player registry. It reports unknown peers and queue overflow;
there is no unbounded allocation or silent registry-capacity growth.

The focused server sends a complete remote base-info/position/cell snapshot,
allows the guest to consume its revision-3 state, then sends the header-only
disconnect on `CHANNEL_SYSTEM`. Native Windows peers and pinned RPCS3
`0.0.42-19745-2dc6cf01` pass. The Cell guest records `identity=1`,
`disconnect=1`, `bridge=1`, and zero failures, while the independent server
records `remote_disconnect=1`. The registry finishes with zero players, one
disconnect event, no unknown disconnect, and no disconnect-queue or capacity
drop. Durable evidence is in
`reports/runtime/wp730-rpcs3-20260821-040600`.

The cumulative GCC 13 OpenMW target compiles and links the disconnect path. It
has 53,602,319 text bytes, 2,746,714 data bytes, 1,640,728 BSS bytes, and a
52,552-byte `.got`, below the 64 KiB single-TOC limit.

This checkpoint deliberately stops short of instantiating an OpenMW actor.
The next integration can now create, update, and delete engine references
without leaving stale registry state when a peer departs. The cumulative full
game retains its known RPCS3 pre-application-entry limitation, so actual remote
actor rendering and network gameplay still require a later physical-PS3 test.

# WP-725 TES3MP remote-player identity registry

WP-725 closes the startup/event boundary required before remote actor
creation. TES3MP uses `ID_PLAYER_BASEINFO` both for the header-only request for
our identity and for full identity packets about other players. A server may
send those consecutively, so treating every message-ID 142 packet during
startup as an acknowledgement can reject a valid session or discard a remote
player.

The retained session now distinguishes the header-only request from a full
base-info payload and preserves early player events in a bounded 64-entry
queue. The normal poller decodes full base-info, position, and cell-change
events from that queue or the live CrabNet receive path.

A fixed-capacity registry coalesces those events by plain 64-bit GUID for up to
32 remote players. Each snapshot independently tracks whether identity,
position, and cell are known, increments a revision on every accepted update,
preserves the existing region when a cell packet says the region did not
change, filters events bearing the local session GUID, and exposes a fair
dirty-snapshot consumer for a future engine actor bridge. It records capacity
drops rather than allocating an unbounded player map.

The test server deliberately sends the header-only base-info request and a
full remote identity back-to-back on the same reliable ordered player channel.
Native Windows peers and pinned RPCS3 `0.0.42-19745-2dc6cf01` pass. The Cell
guest records two consecutive packet-ID 142 markers, `queued=1`, and
`identity=1`; it then combines that identity with the remote position and cell
into one GUID-matched revision-3 snapshot. Registry capacity drops and guest
failures are zero. Durable evidence is in
`reports/runtime/wp725-rpcs3-20260821-035200`.

The cumulative GCC 13 OpenMW target compiles and links with the registry and
startup queue. It has 53,599,175 text bytes, 2,746,170 data bytes, 1,640,472
BSS bytes, and a 52,552-byte `.got`, below the 64 KiB single-TOC limit.

This checkpoint makes remote player state coherent but intentionally does not
instantiate, move, or delete an OpenMW actor. That next step must define safe
cell-store ownership, dynamic NPC/reference lifetime, interpolation, and
disconnect cleanup. The cumulative full game also retains its known RPCS3
pre-application-entry limitation, so physical-PS3 gameplay/network validation
remains required later.

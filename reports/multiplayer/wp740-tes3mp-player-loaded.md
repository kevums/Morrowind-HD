# WP-740 TES3MP post-load player transition

WP-740 closes the stock-server admission boundary that remained after the
remote-player actor bridge. The PS3 client now publishes the real local
player's name, model, race, hair, head, NPC flags, and birthsign, then sends
TES3MP 0.8.1's header-only `ID_LOADED` message (numeric ID 140). Base info uses
`CHANNEL_PLAYER`; loaded uses `CHANNEL_SYSTEM`; both are reliable ordered,
matching the pinned client at commit
`68954091c54d0596037c4fb54d2812313b7582a1`.

OpenMW's `chargenstate == -1` is the engine gate. This is also the condition
OpenMW uses when deciding that saving is eligible, so a new character cannot
announce loaded while name/race/class/birthsign selection is still active. A
loaded save can publish once the running world exists. The bridge sends each
message once, retries a failed loaded send without duplicating successful base
info, resets on session rebind, and suppresses position and cell packets until
loaded has succeeded.

The focused peer now withholds the remote player's base info until it has
received the client's initial empty startup base info, real post-load base
info, and `ID_LOADED`. It processes one client gameplay frame before that
transition and verifies that neither position nor cell traffic escapes. Native
Windows peers and pinned RPCS3 `0.0.42-19745-2dc6cf01` pass with
`preload_gated=1`, `local_baseinfo=1`, `loaded=1`, and the existing identity,
cell, disconnect, and actor-motion checks. Durable evidence is in
`reports/runtime/wp740-rpcs3-20260821-050559`.

The cumulative GCC 13 OpenMW target compiles and links the real engine gate,
loaded bridge, session sender, protocol writer, and remote-actor path. The
result has 53,626,279 text bytes, 2,747,122 data bytes, 1,654,808 BSS bytes,
and a 52,568-byte `.got`, below the 64 KiB single-TOC limit. Its raw ELF SHA-256
is `6b04a35bca05a65c9552b75fcd5756b1998378e8373942c8e7b444e016d19070`.

The focused probe contains no OpenMW world, so it does not execute character
generation or instantiate a remote NPC. It emulates the pinned server's
post-load admission rule rather than launching a full stock server process.
The cumulative full image also retains its known RPCS3 pre-application-entry
stall. The protocol path is now ready for a physical-PS3, two-peer stock-server
test that confirms admission and rendered remote-actor creation.

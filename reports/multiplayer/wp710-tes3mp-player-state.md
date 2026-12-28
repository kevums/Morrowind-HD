# WP-710 TES3MP base-info and player-position runtime

WP-710 corrects the protocol boundary after the TES3MP 0.8.1 system
handshake. `ID_PLAYER_BASEINFO` with a header-only payload is a request, not a
final acknowledgement. The retained session now answers that request with the
standard packet layout before reporting ready. It can subsequently send local
base info and position state and poll/decode remote position state without
exposing CrabNet types to the game-facing state API.

The position layout is pinned to the standard 0.8.1 packet implementation:
message ID and player GUID followed by two compressed 24-byte `ESM::Position`
aggregates (transform and direction). The base-info payload is the five
compressed NPC strings, one-byte NPC flags, compressed birthsign, and reset
flag used by `PacketPlayerBaseInfo` at TES3MP commit
`68954091c54d0596037c4fb54d2812313b7582a1`.

Cross-endian RPCS3 testing found a real Cell portability defect in CrabNet's
generic aggregate compression. A little-endian peer reverses an entire
24-byte aggregate for network order, while a big-endian peer leaves it in
member order. The first diagnostic run therefore decoded `0.5` where `10.25`
was sent. The final serializer applies an involutive six-member reversal only
on big-endian builds, producing and consuming the same wire order as standard
little-endian TES3MP clients and servers.

The final focused Cell probe passed in pinned RPCS3
`0.0.42-19745-2dc6cf01`. Its Windows peer independently confirmed the initial
base-info payload, the local position packet, the sender GUID, every transform
field, and the remote position response. Guest markers report
`baseinfo=1 position_sent=1 remote=1 remote_guid=1 state=1`. The pre-game
TES3MP executable was rebuilt separately and also passed RPCS3; the server
confirmed that it received the corrected base-info response before the menu
handoff probe exited.

Linux and Windows native live-peer runs pass the same bidirectional state
contract. The GCC 13 Cell probe and cumulative OpenMW target both compile and
link. The cumulative target has 53,559,663 text bytes, 2,709,058 data bytes,
1,640,152 BSS bytes, and a 52,528-byte `.got`, still below the 64 KiB
single-TOC limit.

This checkpoint proves the standard base-info and position wire/runtime
contract on Cell. It does not yet claim that OpenMW's live player object feeds
the sender, that remote actors are created or moved in the world, or that
cell/object/world-state packet families are synchronized. Those engine-facing
bridges remain the next work.

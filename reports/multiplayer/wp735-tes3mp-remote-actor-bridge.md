# WP-735 TES3MP remote-player OpenMW actor bridge

WP-735 adds the first engine-facing remote-player implementation. A fixed
32-slot adapter consumes complete GUID-keyed identity/position/cell snapshots,
creates bounded dynamic NPC records derived from the local player's valid base
record, and places a reference only when its initial target cell is active.
That active-cell gate prevents the first appearance of an off-screen peer from
forcing an unrelated exterior cell load on the PS3.

Once created, a remote reference can move between active and inactive cell
stores. Position updates use TES3MP's historical per-axis 80-unit interpolation
threshold and 15x frame-time rate; larger corrections teleport. Rotation and
movement direction are applied to the OpenMW actor so the normal character
controller can animate it. Non-finite transforms and oversized identity/cell
fields are rejected. A changed base-info packet overrides the slot's existing
dynamic record and reloads the reference instead of allocating another record.

Disconnects delete the engine reference and free the GUID slot while retaining
at most one reusable generated record ID per physical slot. Connection loss
clears all remote references. A StateManager hook performs the same cleanup
before `World::clear`, and the Engine destructor provides an idempotent final
guard. The game-shell end trace now reports actor creation, movement,
deferral, deletion, reset, and failure counters.

Native host peers and pinned RPCS3 `0.0.42-19745-2dc6cf01` pass the cumulative
transport scenario plus deterministic near interpolation, far teleport, and
non-finite-target rejection (`actor_motion=1`). Durable focused evidence is in
`reports/runtime/wp735-rpcs3-20260821-043511`.

The focused probe does not contain an OpenMW world, so it does not instantiate
an NPC. The cumulative GCC 13 OpenMW target does compile, link, and retain the
engine update/reset/motion symbols. It has 53,623,455 text bytes, 2,747,082
data bytes, 1,654,744 BSS bytes, and a 52,568-byte `.got`, below the 64 KiB
single-TOC limit.

Rendered remote actors are not yet ready for a meaningful hardware request.
The client still needs to publish the loaded-game transition and real local
base info expected by a stock TES3MP server; without that transition, the
server does not introduce normal connected players. The cumulative full image
also retains its known RPCS3 pre-application-entry limitation. WP-740 should
close the post-load protocol boundary, after which a two-peer physical-PS3
actor test becomes actionable.

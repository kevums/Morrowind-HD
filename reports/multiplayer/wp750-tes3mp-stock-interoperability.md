# WP-750 stock TES3MP two-client interoperability

WP-750 moves the stock-server result beyond single-client admission. A native
anchor enters Balmora first; a dedicated Cell peer then joins through RPCS3.
Both clients use the WP-745 session, gameplay bridge, and GUID-keyed registry.
The focused roles require exact remote base info, position/direction, and cell
state rather than accepting packet presence alone.

The official TES3MP 0.8.1 server admitted both clients with the enforced
Morrowind, Tribunal, and Bloodmoon list. It named them `Native Tester` and
`Cell Tester`, then introduced the existing anchor to the Cell peer. The Cell
guest reports exact remote identity, position, and cell state, one live registry
entry, zero malformed packets, and zero connection losses. The native anchor
independently reports the reciprocal Cell state, receives the server's
disconnect fanout, and drains its registry to zero.

RPCS3 `0.0.42-19745-2dc6cf01` completed the `tes3mpinterop` gate without a
timeout or guest failure. Durable guest, native-anchor, official-server, and
runner evidence is retained in
`reports/runtime/wp750-stock-interop-rpcs3-20260821-061453`. The complete host
CTest suite passes 27 of 27 tests; the synthetic focused peer and stock
single-client modes also pass after the probe refactor.

No new production protocol correction was needed after WP-745. WP-750 adds a
bounded real-server interoperability role, a Cell-default build option, an
RPCS3 evidence gate, and a portable evidence audit. The current physical
package therefore remains WP-745 v1.19 rather than emitting an indistinguishable
engine update.

This result proves transport and remote-state exchange through the stock server
on the Cell implementation. It does not prove an OpenMW world instantiated or
rendered a remote NPC, and it does not cover the server's additional stats,
equipment, animation, combat, or mechanics packets. The production package
still needs the physical PS3 renderer-handoff run with a second peer available.

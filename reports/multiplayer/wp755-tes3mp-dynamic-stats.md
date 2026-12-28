# WP-755 TES3MP dynamic-stat synchronization

WP-755 adds stock TES3MP 0.8.1 health, magicka, and fatigue exchange to
the existing identity, position, cell, and disconnect path. The codec handles
both full and indexed-delta forms of `ID_PLAYER_STATS_DYNAMIC`, including the
aggregate byte reversal performed by CrabNet on the official little-endian
client. The production OpenMW bridge publishes the local player's live dynamic
stats and applies authoritative remote values to the remote actor while
converting TES3MP's old absolute modified maximum to OpenMW 0.51's modifier
delta.

The stock server only forwards player state to peers registered in the same
loaded cell. WP-755 therefore also publishes `ID_PLAYER_CELL_STATE` load and
unload changes after a successful cell change. This is distinct from
`ID_PLAYER_CELL_CHANGE`; both are required by the stock server. Production
shutdown telemetry now reports vitality request/response and application
counters with trace schema 2.

An official TES3MP 0.8.1 server admitted a native anchor and a Cell joining
peer in Balmora. The joining peer answered all four stock post-load requests,
then sent a second, deliberately changed vitality update. Each peer required
exact reciprocal values for all five fields of health, magicka, and fatigue.
Both roles passed with zero malformed packets and zero connection losses, and
the anchor observed the Cell peer's disconnect. The server log confirms both
`ID_PLAYER_CELL_STATE` packets and the same-cell information exchange.

RPCS3 `0.0.42-19745-2dc6cf01` completed the focused Cell peer without timeout
or guest failure. Durable guest, native-anchor, official-server, and runner
evidence is retained in
`reports/runtime/wp755-vitality-rpcs3-20260821-071743`. The complete host CTest
suite passes 28 of 28 tests. The cumulative OpenMW Cell image links with a
52,568-byte `.got`, retains the production vitality bridge and schema-2 trace
markers, and its OpenMW overlay passes a reverse-application check.

WP-755 v1.20 is packaged for the next hardware run as
`artifacts/updates/wp755-v1.20-tes3mp-dynamic-stats-hardware/openmw-ps3-wp755-v1.20-tes3mp-dynamic-stats-hardware-update.gnpdrm.pkg`.
Its SHA-256 is
`b7ca5958d726905aaa6863e5ed2bbd312bb96949faaced835ae0fefb623874f9`.
The raw inventory contains 353 files and no game or mod payload. This package
has not yet run on physical PS3.

The focused result proves the Cell transport, exact wire layout, stock-server
cell membership, bidirectional vitality deltas, and the linked production
bridge. It does not prove that the cumulative game entered an OpenMW world or
rendered a remote actor. The known physical renderer-handoff return to XMB may
still prevent that hardware test from reaching the new gameplay path.

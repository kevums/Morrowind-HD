# WP-745 stock TES3MP 0.8.1 compatibility

WP-745 replaces the synthetic startup assumptions with the actual TES3MP
0.8.1 server contract. The endpoint now carries an ordered list of data-file
names and CRC-32 values. `ID_GAME_PREINIT` writes the stock plugin-count,
per-plugin count/length aggregates, names, and checksums, including the
aggregate field-order adaptation required by the Cell's big-endian ABI.

The stock server does not acknowledge the handshake with an initial
`ID_PLAYER_BASEINFO` request. A session is therefore active after the empty
pre-init acceptance, handshake request, and handshake response. After
`ID_LOADED`, the server requests local base info, position, and cell; the
gameplay bridge now recognizes and answers all three header-only requests.
Base info is published at least 100 ms before loaded without blocking a frame,
so the independently ordered system packet cannot make `OnPlayerConnect` see
an empty identity.

The official Win64 server accepted Morrowind `7B6AF5B9`, Tribunal `F481F334`,
and Bloodmoon `43DD2132`. Native Windows and Linux focused peers pass. More
importantly, the stock server and the dedicated Cell smoke binary pass through
RPCS3 `0.0.42-19745-2dc6cf01`: the guest reports three requests, three
responses, no failures, no malformed packets, and no connection loss; the
server reports `New player is named Cell Tester`. Evidence is retained in
`reports/runtime/wp745-stock-rpcs3-20260821-054100`.

The complete host CTest suite passes 26 of 26 tests, including the native and
forced-big-endian semantic checks and the TES3MP endpoint parser.

The cumulative GCC 13 OpenMW image links the same implementation. It has
53,636,143 text bytes, 2,748,034 data bytes, 1,654,808 BSS bytes, and a
52,568-byte `.got`, below the 64 KiB single-TOC limit. Its SHA-256 is
`221d8a190fe7d20473fb529f244a326a48efc38ebf45e73c5c37ce2812fe7fbf`.

The hardware update is
`artifacts/updates/wp745-v1.19-tes3mp-player-loaded-hardware/openmw-ps3-wp745-v1.19-tes3mp-player-loaded-hardware-update.gnpdrm.pkg`.
It is 20,978,080 bytes with SHA-256
`6472f23043b1d64e1cbcac9eae9bc7f71387f0f693e2791187c04edf66d8093b`.
Its XMB title is `OpenMW PS3 TES3MP WP745`, version `01.19`. The decrypted raw
inventory verifies 412 items (353 files and 59 directories), the three CRC
lines are present, and no owner game/mod content is included.

This proves stock-server transport and post-load request handling on the Cell
implementation, not the cumulative game's RPCS3 entry or physical-console
renderer handoff. The physical PS3 package still needs a run, and the earlier
return to XMB may occur before OpenMW reaches the loaded-world bridge.

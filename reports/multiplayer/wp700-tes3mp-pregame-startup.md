# WP-700 TES3MP pre-game startup gate

WP-700 joins the native pre-game decision boundary to the reusable TES3MP
session runtime. A dedicated build mode links the pre-game RSX shell, savedata,
input handoff, pinned CrabNet transport, and pthread shim into one Cell
executable. Single-player continues without networking. A selected TES3MP mode
must complete the protocol-10 startup sequence and retain an active peer before
the executable reports a successful game handoff.

The RPCS3 runner now has a `tes3mppregame` contract. It enables guest
networking and requires all of the following in one run: the saved pre-game
handoff, `session_mode=1`, published gameplay configuration, a selected TES3MP
session, every startup flag, active peer retention, and `status=ready`.

Pinned RPCS3 `0.0.42-19745-2dc6cf01` passed the combined build. The automated
menu rendered 91 frames, saved all 16 bytes, published binding generation 1,
and then received packet IDs 16, 220, 139, and 142. The guest reported
`selected=1 passed=1 active=1 connected=1 preinit=1 request=1 response=1 ack=1`.
The independent Windows server reported `preinit=1 handshake=1 ack=1` with zero
failures. Evidence is in
`reports/runtime/wp700-tes3mp-pregame-rpcs3-20260821`.

Final artifact hashes:

- raw Cell ELF: `794354f5b93e536a067a3f20a18040609d854c3e875a26ebef9162e5d781cb13`
- sprxlinker-processed ELF: `54e4eb4b05a315198ba76c82ca04490554430f0ad090d5b21f99521e51cbb530`
- EBOOT.BIN: `5048f65bf57818b3d98f23b72b31ccd730b3b216273e9fcbb699fd550dc66b46`

This proves the selection-to-session startup gate in the bounded native shell.
It does not yet make the full OpenMW 0.51 game shell load endpoint configuration
or implement TES3MP gameplay/world-state synchronization.

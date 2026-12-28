# WP-685 genuine TES3MP startup transport

WP-685 moves TES3MP from a source audit to executable transport. The probe
links the pinned CrabNet commit `19e66190e83f53bcdcbcd6513238ed2e54878a21`
and uses TES3MP 0.8.1's exact protocol-10 admission password, pre-init packet,
system-handshake channel, compressed player name, and compressed server
password. It is not a synthetic UDP echo protocol.

The bounded CrabNet overlay supplies PSL1GHT sockets, nonblocking setup,
`sin_len`, masked `netClose`, pthread linkage, and Cell-safe waits. A symbolized
Windows-host test also exposed an upstream undefined conversion from `-1.0` to
an unsigned 64-bit congestion-control time. Clang compiled the affected
function without a return path. The overlay now uses a type-safe integer
sentinel; both the GCC/Linux and Clang/Windows host exchanges pass afterward.

The final Cell executable was built with the pinned GCC 13 PS3 toolchain and
packaged as an NPDRM EBOOT. RPCS3 build `0.0.42-19745-2dc6cf01` ran it headless
with networking enabled. The guest received packet IDs 16, 220, 139, and 142,
reported `connected=1 preinit=1 request=1 response=1 ack=1`, and ended with zero
failures. The independent server reported `preinit=1 handshake=1 ack=1` and
zero failures. Evidence is in
`reports/runtime/wp685-rpcs3-20260821-004105`.

Final artifact hashes:

- raw Cell ELF: `bfbe6e2e69f42830b12e734431fad285991a596e6b9eeb63e7ccb5b43c9decd9`
- sprxlinker-processed ELF: `4690c957e53e48cd3fba8270c23753974d3190b3aa76d787f62e9ac362f0fba5`
- EBOOT.BIN: `5c2ef0a2e97bd34b82cd5f8e90d5cc0cc6ff57eed4effa830edfdfef619e082f`

This proves the real CrabNet/TES3MP startup boundary on Cell under RPCS3. It
does not yet claim full OpenMW 0.51 client integration, gameplay/world-state
synchronization, TES3MP-VR extensions, or physical-PS3 networking.

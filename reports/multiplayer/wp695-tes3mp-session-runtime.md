# WP-695 reusable TES3MP session runtime

WP-695 turns the WP-685 startup probe into a reusable, fail-closed client
session. `Tes3mpSession` owns CrabNet startup and shutdown, retains a live peer
after a successful handshake, classifies startup failures, and records the
bounded packet sequence for diagnostics. The probe now exercises that same
session instead of carrying a second client implementation.

`Tes3mpEndpoint` provides validated OpenMW configuration keys for server host,
port, player name, and server password. It ignores unrelated OpenMW settings,
rejects missing or malformed hosts, invalid ports, oversized fields, duplicate
TES3MP keys, unreadable files, and files larger than 16 KiB. Host tests cover
the parser, defaults, limits, duplicate handling, file loading, and missing or
oversized files.

The refactored client passed native GCC/Linux and Zig/Clang/Windows exchanges.
The GCC 13 Cell build then ran in pinned RPCS3
`0.0.42-19745-2dc6cf01` with networking enabled. It received packet IDs 16,
220, 139, and 142; reported
`connected=1 preinit=1 request=1 response=1 ack=1`; retained an active session;
and ended with zero failures. The independent Windows server validated pre-init,
the compressed name/password handshake, and its acknowledgment with zero
failures. Evidence is in
`reports/runtime/wp695-tes3mp-session-rpcs3-20260821-0200`.

Final artifact hashes:

- raw Cell ELF: `7b8857b26a3027caa8ecb63d05dd7aabb561b7ecfd36bd218395ae7bbde2911b`
- sprxlinker-processed ELF: `d2671cf1c2c21949d28d46387b5a33be3e83314c2ec70eb5e00525e9df5aa5bb`
- EBOOT.BIN: `52af7f505633673a229085726c7a6da0fd17a8857c20a6b4b346143117e85529`

This checkpoint does not yet claim that the pre-game TES3MP selection invokes
the session, that endpoint configuration is consumed by the full OpenMW game
shell, or that gameplay/world-state synchronization is implemented.

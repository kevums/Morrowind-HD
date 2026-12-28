# WP-705 TES3MP full game-shell session gate

WP-705 integrates the reusable TES3MP session into the cumulative OpenMW 0.51
Cell game shell. After the native pre-game handoff selects TES3MP, the shell
loads `/app_home/openmw/openmw.cfg`, validates `tes3mp-host`, `tes3mp-port`,
`tes3mp-player-name`, and `tes3mp-password`, and refuses renderer/engine startup
unless the protocol-10 session is live. Single-player skips networking. The
session remains owned by the game shell and is stopped during normal shutdown
or any later renderer-handoff failure.

Generated OpenMW configs are about 29 KiB, so the file loader now uses a
bounded 256 KiB heap allocation rather than the original 16 KiB stack buffer.
Host tests cover an OpenMW-sized configuration, limits, duplicate keys,
malformed values, file loading, and the oversized-file rejection path. The
checked-in example contains the four endpoint keys without changing the normal
OpenMW configuration contract. No password is written to diagnostics.

The cumulative GCC 13 OpenMW target compiled and linked with the pinned CrabNet
and pthread archives. The final image contains `GameShell::begin`,
`Tes3mp::loadEndpointConfig`, and `Tes3mp::Session::start`; its `.got` is
`0xcd28` (52,520 bytes), below the 64 KiB single-TOC limit. The bounded WP-700
executable already proves the same pre-game selection and session runtime in
pinned RPCS3, including packet IDs 16, 220, 139, and 142.

The full 55 MiB application image was also exercised in pinned RPCS3
`0.0.42-19745-2dc6cf01`. LLVM remained in active module compilation through the
600-second cap with no fatal line and no guest TTY output. A separate static
interpreter run reached RPCS3's established `_sysProcessElf` pre-main boundary
at 6.986 seconds, produced no fatal line, and did not enter `main` before the
bounded run was stopped at 328 seconds. These are full-image emulator entry
boundaries, not TES3MP failures; consequently this report does not claim a
successful full-image session run under RPCS3.

Final artifact hashes:

- raw Cell ELF: `ae92558815d85dfe8ffd63e20dd1e505da7d9ae61b05635547b277cb469311d0`
- sprxlinker-processed ELF: `a9579968d4ec75128373053e4fc0a9351bf300d9d7b3318386c05742a7249090`
- EBOOT.BIN: `16a6878e9417c43142f5963fd8db73c8ad012217f735a1d82304b7b413c6a878`

Physical PS3 testing is the next meaningful validation for this exact full
image. This checkpoint does not claim physical-network success or TES3MP
gameplay/world-state synchronization.

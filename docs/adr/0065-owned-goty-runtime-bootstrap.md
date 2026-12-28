# ADR 0065: cross the owned-GOTY archive and VFS bootstrap boundary

## Status

Accepted for WP-555 through WP-565.

## Context

WP-550 ended deliberately at the user-owned-content boundary. Mounting the
external GOTY installation on the big-endian PPU exposed three independent
host assumptions: classic Morrowind BSA integers were consumed in host byte
order, optional OpenGL capability checks required an OSG context even though
the native RSX front end intentionally has none, and PSL1GHT's standard-library
recursive directory traversal did not descend into the packaged resource tree.

The game data remains user-owned runtime input. It is connected to the external
staging tree and is neither copied into this repository nor emitted by the
no-assets update package.

## Decision

- Decode and encode classic Morrowind BSA header, directory, and hash words as
  explicit little-endian values. Make the BSA test fixtures emit the same disk
  format so big-endian builds exercise the boundary.
- Treat unavailable OSG GL extensions as unsupported optional capabilities.
  Keep the existing desktop behavior once a context has populated the
  extension table.
- On PSL1GHT, build filesystem-backed VFS indexes recursively with the native
  `sysFsOpendir`, `sysFsReaddir`, and `sysFsStat` APIs. Leave the desktop
  `std::filesystem::recursive_directory_iterator` path unchanged.
- Keep pre-game automation diagnostic-only. Restore the standing build cache
  to `OPENMW_PS3_PREGAME_AUTOMATION=OFF` after evidence capture.

## Results

The WP-565 PPU image links successfully and RPCS3 0.0.42's static interpreter
records all three GOTY BSA archives, all three VFS roots, preferred locales,
Lua 5.4.8, the three bundled fonts, and MyGUI core/skin resource opens. The
bounded 1280x720 run reports no hard startup error, emulator fault,
`CELL_ENOMEM`, or configuration mutation and remains live when capture ends.

This evidence closes archive detection, contextless capability discovery, and
packaged-resource recursion. It does not prove a first in-game frame, playable
content, sustained gameplay, or physical-console behavior.

## Consequences

The next resume point is the repeated `Error loading textures/...dds: code 1`
boundary during UI construction. A longer bounded post-marker capture must
first distinguish constrained BSA reads from DDS decoding or texture byte-order
handling. No texture fix is selected by this decision.

# WP-525 compact PPU application image evidence

WP-525 reduces the complete Cell application image without removing product
features. The opt-in overlay keeps `-O2`, narrows compact code-generation flags
to `components`, `openmw-lib`, and `openmw`, and retains the exact full build
graph. GCC 13.2's unsupported PS3 `-Os` save/restore path was tested and
rejected; it is not part of the production policy.

## Footprint result

Against v0.71, the deterministic v0.73 debug ELF is 103,338,936 bytes smaller,
loadable text is 5,691,936 bytes smaller, and ELF `.text` is 5,429,136 bytes
smaller. The finalized two-file rolling package is 18,337,136 bytes, a
1,700,544-byte reduction. Link-map attribution shows 4,270,668 bytes saved in
`openmw-lib` and 1,038,620 bytes in `components`; the largest individual
savings are in the existing Lua/store translation units rather than removed
subsystems.

The final ELF still exports the native game-shell entry, Move hardware,
continuous ArcDash, full actor-shape collision sweep and clearance, and
ordinary OpenMW movement-queue symbols. Lua, fixed-pane UI, terrain,
navigation, audio, physics, world, RSX bridges, and PS3 input all compiled in
the 838-step target.

## Controlled RPCS3 result

The v0.72 and v0.73 comparison uses RPCS3 0.0.30 with the same executable,
global configuration hash, LLVM decoder, four compile threads, and disabled
LLVM precompilation. v0.73's cold and warm passes completed 375 module
compilations, but a settled-cache pass still reproduced the fixed JIT-region
failure at 16.013253 seconds with request `0xd1ff0`. The smaller image therefore
does not clear RPCS3 0.0.30's LLVM limit.

The exact v0.73 SELF did reach `_sysProcessElf` under 0.0.30's static
interpreter at 8.204629 seconds and remained fatal-free through the strict
601.016-second window. RPCS3 0.0.42 additionally reached the same loader
boundary under both LLVM and static decoding; its LLVM run was OOM-free, but
that cross-version outcome is not attributed to footprint reduction alone.

No run emitted `OPENMW_PS3_GAME_SHELL_BEGIN`. The correct boundary is package
and loader acceptance only. The updated physical procedure is
`docs/wp525-hardware-game-shell-entry-check.md`.

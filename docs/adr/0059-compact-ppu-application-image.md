# ADR 0059: compact the complete PPU application image

## Status

Accepted for WP-525.

## Context

WP-520 proved that RPCS3 loader setup was not OpenMW application entry. The
v0.71 production SELF reached `_sysProcessElf` with static interpretation but
RPCS3 0.0.30's LLVM decoder exhausted its fixed JIT region. The complete debug
ELF was 1,082,355,424 bytes, its loadable `ppu-size` text was 58,919,935 bytes,
and its ELF `.text` section was 44,949,392 bytes.

A linker map showed that `openmw-lib` and `components` supplied 61.6 percent of
the final `.text`, with the largest contributors concentrated in template-heavy
Lua bindings. Removing Lua, GUI, world, physics, Move, or renderer features
would violate the product scope, so footprint reduction had to preserve the
complete source and link graph.

An exploratory `-Os` build was rejected. GCC 13.2 selected an out-of-line
PowerPC GPR save/restore path and hit the `rs6000_savres_routine_name` backend
assertion because that helper route is unsupported for the PS3 ABI. WP-525 does
not use or claim `-Os`.

## Decision

- Add the opt-in `OPENMW_PS3_SIZE_OPTIMIZED_IMAGE` overlay option, gated on the
  existing native Cell configuration.
- Keep `-O2` and apply compact alignment, loop-unrolling, block-order, and
  bounded-inline options only to the complete `components`, `openmw-lib`, and
  final `openmw` targets.
- Preserve all 838 build steps, 369 OpenMW archive members, 444 component
  archive members, and the required game-shell, RSX, Move, ArcDash, Lua, world,
  physics, audio, and GUI paths.
- Compare RPCS3 behavior only within a pinned emulator version. Newer-emulator
  observations may be reported as a cross-version check but cannot establish
  that code size alone changed the older allocator boundary.

## Results

The deterministic v0.73 debug ELF is 979,016,488 bytes with SHA-256
`3fab56faaec1efa9558679039641556af4b055e631b654ff2c3d693971ba42e6`.
Loadable text fell by 5,691,936 bytes (9.660 percent), ELF `.text` by 5,429,136
bytes (12.078 percent), and the finalized package by 1,700,544 bytes (8.487
percent) versus v0.71. `openmw-lib` linked text fell 20.023 percent and
`components` linked text fell 16.465 percent.

RPCS3 0.0.30 remains unable to allocate the final LLVM JIT region. After its
cold and warm cache-building passes, a settled-cache run compiled no modules,
loaded 343 cached modules, and repeated `JIT: Out of memory (size=0xd1ff0,
align=0x10)` at 16.013253 seconds. Its static interpreter read the OPD at
1.462576 seconds, registered `_sysProcessElf` at 8.204629 seconds, and then ran
to the strict 601.016-second timeout without a fatal line or guest marker.

RPCS3 0.0.42 is useful independent forward-compatibility evidence. Its warm
LLVM pass compiled all 66 modules it began, registered `_sysProcessElf` at
138.151890 seconds, and ran for 601.415 seconds without OOM. Its static decoder
also reached the loader boundary. Because this is a different RPCS3 version,
that result is not attributed solely to WP-525's size reduction.

## Consequences

v0.73 replaces v0.71 as the smallest complete rolling game-shell baseline and
is the package to use for the physical-console entry check. The optimization is
material and keeps the full feature graph, but neither RPCS3 version produced
`OPENMW_PS3_GAME_SHELL_BEGIN`. OpenMW `main`, live gameplay, performance, and
physical-console behavior remain unproved.

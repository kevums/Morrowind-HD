# ADR 0058: do not accept RPCS3 loader setup as OpenMW entry

## Status

Accepted for WP-520.

## Context

WP-470 through WP-510 accepted the exact packaged SELF when RPCS3 reached the
repeatable `_sysProcessElf` registration boundary with no fatal log lines. That
was useful evidence that the package and loader accepted the executable, but
the runner also cleared its timeout classification when this boundary appeared
without a guest marker. It therefore could not answer the stronger question:
does the complete executable enter the PS3 game-shell bootstrap?

The v0.71 executable is also too large for RPCS3's fixed LLVM JIT region.
Attempting to configure `Interpreter (dynamic)` did not provide a third PPU
route. RPCS3's own configuration dump reverted the request to
`Recompiler (LLVM)`. The upstream enum at RPCS3 commit
`2f3c0f04d2b2cc5b47c97313623685220874f50f` exposes dynamic interpretation for
SPU, while PPU exposes only `Interpreter (static)` and `Recompiler (LLVM)`:
`rpcs3/Emu/system_config_types.cpp`.

## Decision

- Add `ContinuePastLoaderBoundary` to the game-shell evidence runner. In this
  mode `_sysProcessElf` is recorded but never stops the process, clears a
  timeout, or satisfies the final exit gate. Only the requested guest marker
  is success.
- Add an explicit `EvidenceWorkPackage` label so new evidence is not emitted
  under the historical WP-470/WP-480 label.
- Record both requested and effective PPU decoder. Parse the effective value
  from RPCS3's captured configuration dump and state whether the request was
  honored. Do not expose a nonexistent dynamic PPU option.
- Preserve the old loader-only classification when strict continuation is not
  requested so historical reproduction remains compatible.
- Keep every decoder override in an isolated `--config` file and verify the
  global RPCS3 configuration hash before and after the run.

## Results

The exact v0.71 EBOOT with SHA-256
`21e4dac522990eb6138c26dfb16552e332bfcff364cded9d0a0c564cb9030821`
ran under the effective static PPU interpreter for 601.074 seconds. RPCS3 read
the OPD at 1.493407 seconds and registered `_sysProcessElf` at 9.558100
seconds. It emitted no fatal line, but never produced the independent
`OPENMW_PS3_GAME_SHELL_BEGIN` file marker. The corrected result is therefore
`loader_boundary_observed=true`, `marker_observed=false`, and
`timed_out=true`.

An exploratory override requesting `Interpreter (dynamic)` with LLVM
precompilation disabled was rejected by RPCS3's PPU configuration surface: its
own dump reported `Recompiler (LLVM)`, loaded cached LLVM modules, and exhausted
the same JIT allocation (`size=0xd0c56`) at 17.565971 seconds. This is decoder
coercion evidence, not a dynamic-PPU execution result.

## Consequences

RPCS3 0.0.30 cannot currently answer whether this production SELF enters
OpenMW. LLVM fails for host JIT-address-space reasons; static interpretation
passes loader setup but remains before application entry for the complete
strict window. No source, EBOOT, or package was changed in WP-520.

The next emulator-side engineering direction is material executable/JIT
footprint reduction, not another decoder label. In parallel, the exact v0.71
package is ready for the bounded physical-console entry procedure in
`docs/wp520-hardware-game-shell-entry-check.md`.

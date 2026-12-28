# WP-520 strict RPCS3 application-entry evidence

WP-520 corrects the game-shell runner's success boundary. In strict mode,
RPCS3 reaching `_sysProcessElf` is recorded as loader progress but cannot stop
the run, clear its timeout, or stand in for the independent
`OPENMW_PS3_GAME_SHELL_BEGIN` guest marker.

## Certified strict run

The exact v0.71 EBOOT (`21e4dac...21`) ran with RPCS3's effective
`Interpreter (static)` PPU decoder. RPCS3 read the OPD at 1.493407 seconds,
registered `_sysProcessElf` at 9.558100 seconds, and continued until the
601.074-second strict timeout. It produced no fatal line and did not produce
the game-shell entry marker. The correct classification is therefore loader
accepted, application entry unproved.

The isolated decoder override left the global RPCS3 configuration unchanged.
The runtime JSON, text result, configuration override, RPCS3 log, and empty TTY
log are retained under
`reports/runtime/wp520-game-shell-static-strict` with hashes in the JSON
certificate.

## Decoder diagnostic

RPCS3's PPU decoder enum at upstream commit
`2f3c0f04d2b2cc5b47c97313623685220874f50f` exposes only static interpretation
and LLVM recompilation. Dynamic interpretation belongs to the SPU decoder
surface. An exploratory isolated configuration that requested
`Interpreter (dynamic)` was consequently reported by RPCS3 as
`Recompiler (LLVM)` and failed with the known JIT out-of-memory allocation at
17.565971 seconds. Its override and raw logs are retained solely as coercion
diagnostics.

## Boundary and next gate

This evidence does not claim OpenMW `main`, the native game shell, gameplay,
or physical-console execution. The remaining bounded entry check is documented
in `docs/wp520-hardware-game-shell-entry-check.md`. Emulator-side work should
target executable/JIT footprint reduction instead of another decoder label.

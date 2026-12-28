# WP-530 ordered startup-stage trace evidence

WP-530 adds a six-stage, append-only diagnostic trace around the complete
game-shell entry path. The earliest record is the first PS3 statement in
OpenMW `main`; later records cover `GameShell::begin`, entry and return from the
native pre-game loop, validated pre-game state, and renderer handoff. Numeric
records keep the Cell-side footprint small, while the host runner decodes them
to stable names. The existing game-shell success marker remains unchanged and
still occurs only after pre-game validation and renderer-boundary reset.

## Exact artifact

The deterministic v0.74 debug ELF is 979,017,880 bytes with SHA-256
`9284480dddf3d4261f796580ff51f76578693bc4bc15903e4730775a40539b36`.
The trace adds 480 bytes of loadable text, 24 bytes of data, and 1,392 debug
ELF bytes to v0.73. The finalized two-file update is 18,337,264 bytes with
SHA-256
`dc1b574bdcf5f7665e719217b4c67b6edda9225f9ce217638936987a95ca6799`.
No feature was removed, and the linked image retains the game shell, native
pre-game, Move/ArcDash path, renderer, and complete OpenMW feature graph.

## Controlled result

The exact packaged EBOOT was run for 180 seconds with static PPU interpretation
and strict continuation past the loader boundary on RPCS3 0.0.30 and 0.0.42.
Both versions read the OPD, registered `_sysProcessElf`, emitted no fatal line,
and timed out. Neither run produced the stage file, a stage line on TTY, or the
later production success marker. The global RPCS3 configuration hash was
unchanged by both runs.

This narrows the emulator evidence without overclaiming it: OpenMW `main` was
not observed. An absent file is not proof that `main` can never execute, but
the new first-statement file and stdout record remove the old ambiguity where
the only marker lived after an interactive pre-game loop. The next decisive
check is the exact v0.74 package on physical hardware using
`docs/wp530-hardware-startup-stage-check.md`.

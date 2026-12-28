# WP-770 legal minimal-content engine loop

WP-770 advances the exact WP-760 EBOOT beyond the previous no-content exit
without using or packaging user-owned Morrowind data. The diagnostic stage is
RPCS3-only. It reconstructs the 353-file WP-760 payload from its pinned
manifest, rejects any source hash drift, preserves EBOOT SHA-256
`2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c`,
and adds one generated `.omwgame` fixture.

The 3,058-byte fixture has SHA-256
`d3b4810107de94d9cd5cb7fff558b04b8d060456d3dbf82c3771d77cf97e3093`.
It contains 42 ESM3 records: six core time globals, one class, one race, the
`Player` NPC, six narrowly required float GMSTs, and all 27 skill indices. It
contains no cells, references, meshes, textures, Bethesda data, or third-party
mod data. It is a deterministic engine-entry diagnostic, not replacement game
content and not a distributable package.

## RPCS3 localization

The fixture was expanded only when a static-interpreter run identified an
exact startup dependency. The boundary sequence was:

```text
month global -> NPC class -> NPC race -> Player -> fSwimHeightScale
-> fStromWindSpeed -> 27 skills -> fPCbaseMagickaMult
-> fUnarmoredBase1/fUnarmoredBase2 -> fMessageTimePerChar
-> stable engine loop
```

The first run exposed a harness false positive: OpenMW logged `Fatal error:`
after `Quitting peacefully`, but the older classifier did not recognize that
prefix. The runner now classifies OpenMW fatal lines, supports a named work
package and configurable post-session grace, and has a dedicated engine-loop
gate. The gate requires diagnostic content loading, OpenMW engine entry, no
fatal, no peaceful exit, and the RPCS3 process still running after at least 30
seconds. It retains the rule against live-reading the guest handoff trace.

## Final RPCS3 result

The final run used RPCS3 `0.0.42-19745-2dc6cf01`, the static PPU interpreter,
and the official TES3MP 0.8.1 server on `127.0.0.1:25565`. It passed in 51.933
seconds:

```text
session_ready=True
renderer_handoff_ready=True
engine_entry_observed=True
diagnostic_content_loaded=True
process_alive_after_grace=True
engine_loop_observed=True
peaceful_shutdown_observed=False
fatal_lines=0
passed=True
```

Evidence is under
`reports/runtime/wp770-minimal-content-engine-loop-static-ppu` (ignored
runtime output) and is hash-pinned in the JSON report. A preceding 60-second
observation also survived without a fatal or peaceful exit. The active loop
continued emitting rendering activity until the harness stopped RPCS3.

This proves legal content parsing and a stable rendered engine/menu loop for
the exact cumulative EBOOT. It does not prove a loaded cell, world draw,
playable game, TES3MP post-load gameplay, or physical-hardware success. The
hardware handoff trace the user reported absent remains absent and is not
treated as a pass.

The next bounded checkpoint is a legal empty diagnostic cell with a
deterministic start-cell path, followed by an RPCS3 gate for cell activation
and native world-draw evidence. Another physical PS3 test should wait until
that produces a concrete package and collection procedure.

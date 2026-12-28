# ADR 0313: Localize and relax the pregame side-effect gate

## Context

WP1158 v1.93 returned to XMB on physical PS3. Its build-specific WP1143
header was current, while the latest WP530 suffix was exactly startup stages
1, 2, 3, and 4. Stage 4 is `PreGameReturn`; stage 5 (`PreGameReady`) and stage
6 (`RendererHandoff`) were absent. No current engine record existed.

The supplied WP942 file is definitively stale: its hash is the exact retired
WP948-era hash, and the WP1157 image does not contain that path. Other fixed
marker files are deterministic and cannot identify a current build by content
alone.

The game shell required both the core pregame handoff and two optional side
effects—combined-load telemetry configuration and a diagnostic marker write.
Failure of either optional operation caused a normal `begin()` failure and
immediate return to XMB before OpenMW started.

## Decision

WP1159 separates the pregame decision into explicit predicates. It overwrites
the physically proven WP1143 file after each of four phases, so the last
completed phase survives without append ambiguity. The snapshot includes the
status, selector, display, RSX, configuration, publication, binding, display
plan, performance, and marker results.

Only the core handoff remains fatal. Performance telemetry and the diagnostic
marker are attempted and recorded, but cannot prevent the OpenMW renderer from
starting.

## Evidence boundary

RPCS3 accepted the exact WP1159 image under the static interpreter. Its root
trace contained the phase-4 snapshot followed by engine and parse records;
renderer handoff, engine loop, and `Morrowind.esm` loading passed with zero
fatal lines. This is emulator evidence only. WP1160 v1.94 remains pending on
physical PS3.

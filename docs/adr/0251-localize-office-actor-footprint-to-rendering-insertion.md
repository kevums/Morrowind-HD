# ADR 0251: Localize the office actor footprint to rendering insertion

## Context

WP-1074 showed that the Census Office transition consumes essentially all of
its roughly 14.9 MiB combined allocator/system headroom and that the door
guard, captain, and class-choice actors account for about 7.71 MiB. WP-1075
bracketed the normal scene substages for exactly those three actors in `Seyda
Neen, Census and Excise Office`. It did not change insertion order, actors,
content, or cache capacities.

The first two launches are excluded because the diagnostic content junction
incorrectly targeted the Morrowind install root rather than its `Data Files`
directory. Both stopped before loading `Morrowind.bsa`; neither says anything
about the probe or office. After correcting only that junction, two warm runs
used the established RPCS3 configuration and each produced all 54 records and
27 complete before/after pairs.

## Decision

Retain WP-1075 as measurement evidence, remove its active telemetry, and
restore WP-1068 before the next experiment.

Rendering insertion is the dominant actor-memory owner. The confirmation run
measured 7,714,032 allocator-used bytes across the three complete actor calls.
`insertObjectRendering` accounted for 7,490,176 bytes, or 97.10 percent. The
other totals were 10,496 bytes for mechanics registration, 203,952 for physics,
zero for ripple/looping particles, and 9,312 for Lua notification. The first
accepted run reproduced the split within hundreds of bytes.

The door guard remains the largest actor: its rendering insertion alone used
about 4.99 MiB. Therefore the next boundary is inside the shared
`Objects::insertNPC` path, separating `NpcAnimation` construction, object-map
insertion, and listener attachment for the same three single-player actors.
Earlier TES3MP diagnostics may inform placement, but they are not substituted
for this single-player measurement.

## Consequences

Mechanics, physics, particles, and Lua are ruled out as primary fixes for this
office boundary. No actor or gameplay content is removed, and no behavior
optimization is selected until the rendering owner is decomposed further.

Both accepted runs were deliberately stopped after the measurement because the
known office failure cannot satisfy the outer product handoff gate. That timeout
does not weaken the complete, paired WP-1075 measurement.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

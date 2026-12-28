# ADR 0252: Localize the office rendering footprint to NpcAnimation

## Context

WP-1075 showed that rendering insertion owns 97.10 percent of the measured
footprint for the door guard, captain, and class-choice actors in `Seyda Neen,
Census and Excise Office`. WP-1076 bracketed the normal `Objects::insertNPC`
path for exactly those three single-player actors. It did not change insertion
order, actors, content, or cache capacities.

The first two launches are excluded because LLVM compilation consumed the
300-second windows before a guest session or WP-1076 trace began. A longer
cold-to-session run and a warm confirmation then produced all 36 records and
18 complete before/after pairs. Both measurement gates passed. Their later
timeouts occurred only after the complete diagnostic was captured.

## Decision

Retain WP-1076 as measurement evidence, remove its active telemetry, and
restore WP-1068 before the next experiment.

`NpcAnimation` construction is effectively the entire measured
`Objects::insertNPC` footprint. The warm confirmation measured 7,489,728
allocator-used bytes across the bracketed substages. Animation construction
accounted for 7,487,664 bytes, or 99.972 percent. `insertBegin` used 1,872
bytes, object-map insertion used 192 bytes, and the actor-mask and both listener
attachments had zero net allocator-used deltas. The cold-to-session run
reproduced the split: 7,487,328 of 7,489,408 bytes belonged to animation
construction.

The door guard remains the largest target, with about 4.99 MiB consumed in its
animation construction alone. Therefore the next boundary is inside
`NpcAnimation` construction for these same three actors, separating inherited
construction from `updateNpcBase` and its resource-loading layers. Earlier
TES3MP measurements may guide probe placement, but they do not replace this
single-player proof.

## Consequences

Object-map insertion and listener attachment are ruled out as primary fixes.
No actor or gameplay content is removed, and no behavior optimization is
selected until the animation owner is decomposed further.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

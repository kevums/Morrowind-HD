# ADR 0254: Split the office updateNpcBase footprint

## Context

WP-1077 showed that `NpcAnimation::updateNpcBase` owns 99.91 percent of the
measured constructor footprint for the door guard, captain, and class-choice
actors in `Seyda Neen, Census and Excise Office`. WP-1078 bracketed 15 normal
ordered layers inside that method for exactly those three single-player actors.
It did not change execution order, actors, content, or cache capacities.

One cold-to-session run and one warm confirmation each produced all 90 records
and 45 complete before/after pairs. Both measurement gates passed. Their later
timeouts occurred only after the complete diagnostic was captured at the known
office boundary.

## Decision

Retain WP-1078 as measurement evidence, remove its active telemetry, and
restore WP-1068 before the next experiment.

The footprint has two co-dominant owners. In the warm confirmation,
`updateParts` consumed 3,698,384 allocator-used bytes, or 49.43 percent of the
7,481,344-byte `updateNpcBase` total. Attaching the base animation source
consumed 3,638,256 bytes, or 48.63 percent. Creating the skeleton object root
used 144,000 bytes, or 1.92 percent. Every other measured layer together used
only 704 bytes. The cold-to-session run reproduced the same split within a few
hundred bytes.

`updateParts` is marginally larger and constructs visible NPC body/equipment,
so it is decomposed first. Base `addAnimSource` remains an explicit second
owner and will be decomposed afterward rather than treated as solved.

## Consequences

Record lookup, head/hair path resolution, vampire selection, skeleton path
selection, secondary/default/custom animation branches, first-person setup,
and weapon-time update are ruled out as primary fixes. No body part, actor, or
animation content is removed.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

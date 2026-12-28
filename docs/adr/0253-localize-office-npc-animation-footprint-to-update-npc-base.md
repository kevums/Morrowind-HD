# ADR 0253: Localize the office NpcAnimation footprint to updateNpcBase

## Context

WP-1076 showed that `NpcAnimation` construction owns 99.97 percent of the
measured `Objects::insertNPC` footprint for the door guard, captain, and
class-choice actors in `Seyda Neen, Census and Excise Office`. WP-1077
bracketed the complete constructor and its normal base/body layers for exactly
those three single-player actors. It did not use placement construction or
change allocation, construction, actors, content, or cache capacities.

The first two launches are excluded because LLVM compilation consumed their
300-second windows before a guest session or trace. A longer cold-to-session
run and a warm confirmation each produced all 72 records and 36 complete
before/after pairs. Both measurement gates passed; their later timeouts occurred
only after the complete diagnostic was captured at the known office failure.

## Decision

Retain WP-1077 as measurement evidence, remove its active telemetry, and
restore WP-1068 before the next experiment.

`NpcAnimation::updateNpcBase` is effectively the entire constructor footprint.
The warm confirmation measured 7,487,584 allocator-used bytes across the three
constructors. `updateNpcBase` accounted for 7,480,944 bytes, or 99.911 percent,
leaving only 6,640 bytes across allocation, inherited/member setup, time
sources, callbacks, and other constructor-body work. The cold-to-session run
reproduced the split: 7,480,512 of 7,487,120 bytes belonged to `updateNpcBase`.

The door guard remains the largest target at about 4.99 MiB per constructor.
Therefore the next boundary is inside `updateNpcBase` for these same three
single-player actors, separating ordered resource and scene-construction
layers. Earlier multiplayer evidence may guide probe placement, but it does
not replace this single-player proof.

## Consequences

Constructor setup, animation-time sources, light callbacks, container lookup,
and listener work are ruled out as primary fixes. No actor or gameplay content
is removed, and no optimization is selected until the `updateNpcBase` owner is
decomposed further.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

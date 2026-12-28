# ADR 0255: Localize office updateParts retention to visible attachments

## Context

WP-1078 showed that `NpcAnimation::updateParts` and the base
`addAnimSource` each retain about half of the measured office NPC rebuild
footprint. WP-1079 bracketed the total, all 14 equipment slots, head and hair,
the body-part lookup and enclosing assembly, all 25 attachable bare-body parts,
and arrow handling for exactly the door guard, captain, and class-choice actors
in `Seyda Neen, Census and Excise Office`.

The diagnostic is PS3-only and measurement-only. It does not change attachment
order, equipment, actors, cache capacities, or world content. The cold and warm
RPCS3 runs each produced 282 records and 141 complete before/after pairs.

## Decision

Retain WP-1079 as measurement evidence, remove its active telemetry, and
restore WP-1068 before the next experiment.

Visible mesh attachment owns essentially the entire `updateParts` footprint.
In the warm confirmation, equipment slots retained 2,432,768 bytes (65.79
percent), bare-body assembly retained 888,096 bytes (24.02 percent), and head
and hair retained 376,672 bytes (10.19 percent). Everything else retained only
320 bytes.

The largest stable leaves are the cuirass slot at 1,059,984 bytes, the two
bare right-hand attachments at 666,656 bytes total, and the robe slot at
518,464 bytes. The cold run reproduced those totals within 400 bytes for each
reported owner. The next experiment therefore decomposes
`addPartGroup`/`addOrReplaceIndividualPart` through template lookup, instance
clone, bone attachment, and holder retention. Any optimization must preserve
each actor's appearance and equipment. Base `addAnimSource` remains the
separate second owner and is still scheduled afterward.

## Consequences

Inventory lookup, empty slots, visibility toggles, body-part table lookup, and
arrow handling are ruled out as primary fixes. Content suppression and actor
suppression are not acceptable optimizations.

The warm run completed all measurements and then terminated on
`std::bad_alloc` while later office furniture was being rendered. The
measurement gate passed, but the runtime/product gate did not; this failure is
evidence that the remaining retained mesh footprint still consumes required
room margin, not evidence of a completed office path.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office completion, exterior population,
ordinary single-player, physical-PS3, and TES3MP gates remain open.

# ADR 0220: Localize the exterior actor failure to updateNpcBase

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1041
- Production target behavior changed: no

## Context

WP1040 localized the settled exterior TES3MP remote actor failure to the
ordinary `new NpcAnimation(...)` expression. That boundary still combined raw
object allocation, two base constructors, member initialization, and the
`NpcAnimation` constructor body.

WP1041 used an opt-in placement-new wrapper to separate raw storage allocation
from construction. Its accepted run retained the three outer failure traces and
completed the full actor create, update, disconnect, and cleanup lifecycle. Raw
storage allocation succeeded. `Animation` and `ActorAnimation` completed, as did
the reached `NpcAnimation` member and body checkpoints. The trace then emitted
`before:update_npc_base` followed by `exception:update_npc_base` with
`std::bad_alloc`. `complete:npc_animation` and return from placement construction
were not reached.

The ID plus missing-content-file predicate also matched three local-player
constructors during startup. Those 60 records precede the unique
`before:raw_storage_allocation` boundary, which exists only in the remote
`Objects::insertNPC` placement-new path. The accepted verifier therefore scopes
the remote sequence at that unique boundary and requires exactly one occurrence.

Available memory fell from 1,941,504 to 1,155,072 bytes across the call, a
786,432-byte reduction. The absolute samples shifted down by 1,703,936 bytes
from WP1040, so they remain instrumentation-instance measurements rather than a
production threshold.

## Decision

Classify the immediate failure boundary as the call to
`NpcAnimation::updateNpcBase()` from the `NpcAnimation` constructor body.

Raw `NpcAnimation` storage allocation, `Animation` construction,
`ActorAnimation` construction, and the preceding `NpcAnimation` initialization
steps are no longer competing immediate causes. Do not yet attribute the throw
to skeleton loading, part creation, animation-source attachment, or another
specific operation inside `updateNpcBase`.

WP1042 will add ordered, trace-only checkpoints inside `updateNpcBase`, covering
source clearing, old-part removal, record/model resolution, skeleton selection,
`setObjectRoot`, `updateParts`, animation-source attachment, first-person setup,
and weapon-time update. Production memory and renderer policy remain unchanged.

## Consequence

The next independently testable gap is entirely inside `updateNpcBase`; another
physical PS3 run cannot improve this source-level boundary. No hardware package
or hardware test is requested.

This remains RPCS3 implementation evidence. The automated visible-world gate
passed, but the captured frame is not certified as visually correct. Exterior
remote-actor native submission, sustained TES3MP, and the separate single-player
and TES3MP physical start-to-visible-world gates remain open.

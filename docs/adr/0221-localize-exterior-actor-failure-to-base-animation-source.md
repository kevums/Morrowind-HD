# ADR 0221: Localize the exterior actor failure to the base animation source

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1042
- Production target behavior changed: no

## Context

WP1041 localized the settled exterior TES3MP remote actor failure to
`NpcAnimation::updateNpcBase()`. That function still combines old-view cleanup,
actor record and model resolution, skeleton creation, body-part assembly,
animation-source attachment, and final time-source setup.

WP1042 enabled a distinct, opt-in observer over the checkpoints that already
exist in `updateNpcBase`. It did not activate the older deep-memory telemetry
scope, keyframe preload, cache clearing, or base-animation reporting policy.
The accepted trace was scoped after the unique WP1041 remote raw-storage marker,
because the local player also satisfies the ID and missing-content-file
predicate.

The remote trace completed source clearing, part removal, actor record and
head/hair resolution, vampire-head resolution, default skeleton and custom-model
resolution, `setObjectRoot`, and `updateParts`. It then emitted
`checkpoint:base_anim_source_before` followed by
`exception:base_anim_source_before` with `std::bad_alloc`. The corresponding
operation is `addAnimSource(base, smodel, false)`; its ready checkpoint was not
reached.

Available memory fell from 4,694,016 to 3,907,584 bytes, again a 786,432-byte
reduction. Both absolute samples are 2,752,512 bytes higher than WP1041, so the
absolute values remain instrumentation-instance measurements rather than
production thresholds.

## Decision

Classify the immediate failure boundary as base animation-source attachment
inside `NpcAnimation::updateNpcBase`, specifically the call to
`Animation::addAnimSource(base, smodel, false)`.

Skeleton selection, object-root construction, and body-part assembly are no
longer competing immediate causes for this run. Do not yet attribute the throw
to keyframe-path construction, VFS lookup, `AnimSource` allocation, keyframe
loading, controller cloning, animation-group indexing, controller-source
assignment, accumulation-root selection, or blend-rule loading inside
`addAnimSource`.

WP1043 will add a target-scoped, behavior-preserving observer over the existing
`addAnimSource` and `addSingleAnimSource` checkpoints. It will not activate the
older deep-memory behavior branches.

## Consequence

The next independently testable gap is inside the base animation-source call;
another physical PS3 run cannot improve this source-level boundary. No hardware
package or hardware test is requested.

This remains RPCS3 implementation evidence. The automated visible-world gate
passed, but the captured frame is not certified as visually correct. Exterior
remote-actor native submission remains zero. Sustained TES3MP and the separate
single-player and TES3MP physical start-to-visible-world gates remain open.

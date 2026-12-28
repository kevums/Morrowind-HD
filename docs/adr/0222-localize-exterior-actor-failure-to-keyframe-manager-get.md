# ADR 0222: Localize the exterior actor failure to KeyframeManager::get

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1043
- Production target behavior changed: no

## Context

WP1042 localized the settled exterior TES3MP remote actor failure to the base
`Animation::addAnimSource(base, smodel, false)` call. WP1043 enabled the
existing `addAnimSource` and `addSingleAnimSource` checkpoints only while that
remote base-source call was active. A scope destructor emitted the final
checkpoint name during exception unwinding; WP1042 independently retained the
outer `std::bad_alloc` type.

The accepted trace completed keyframe-path construction, the single-source
entry, VFS existence testing, and `AnimSource` allocation. It then emitted
`checkpoint:keyframe_get_before` followed by
`exception:keyframe_get_before`. `keyframe_get_ready` was not reached. The
resolved operation is `Resource::KeyframeManager::get(baseKfPath)`.

Available memory again fell from 4,694,016 to 3,907,584 bytes across the
throwing boundary, a 786,432-byte reduction. These are diagnostic-instance
measurements rather than production thresholds.

## Decision

Classify the immediate failure boundary as the base keyframe load through
`Resource::KeyframeManager::get`. VFS path existence and the small
`AnimSource` allocation are no longer competing immediate causes.

Do not yet attribute the throw to the keyframe object cache, holder allocation,
`NIFFile` allocation, VFS stream acquisition, NIF parsing, KF conversion, or
cache insertion inside `KeyframeManager::get`.

WP1044 will add a target-path, behavior-preserving observer over the existing
`KeyframeManager::get` checkpoints and correlate its unwind marker with the
inherited `std::bad_alloc`.

## Consequence

The next independently testable gap remains entirely inside the emulator/static
evidence boundary. No hardware package or hardware test is requested.

The automated RPCS3 visible-world gate passed, but the frame is not certified as
visually correct and RPCS3 is not physical-PS3 evidence. Exterior remote-actor
native submission remains zero. Sustained TES3MP and the separate single-player
and TES3MP physical start-to-visible-world gates remain open.

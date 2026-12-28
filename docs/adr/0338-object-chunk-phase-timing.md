# ADR 0338: Bound the next distant-object investigation with chunk phase timing

## Status

Accepted for diagnostic evidence; not a production-policy change.

## Context

WP1206 hardware evidence reports that frame-packed stereo enters correctly but land and distant objects populate very slowly. WP1216 RPCS3 evidence shows eight initial distant-object chunks completing over roughly one second. Existing counters preserve the candidate set and report model-resolution cache behavior, but they do not separate collection, template loading, bounds, scene analysis, cloning, optimization, and compile-queue costs.

## Decision

On the PS3 bounded-object-paging route only, measure the first 32 chunk builds with `std::chrono::steady_clock`. Emit exclusive top-level phase durations and nested expensive-operation totals under `OPENMW_PS3_WP1217_OBJECT_CHUNK_TIMING schema=1`.

The trace does not change chunk budgets, candidate ordering, accepted instances, water, stereo, cursor behavior, or production settings. Timing calls stop after the bounded sample.

## Consequences

RPCS3 can identify which stage dominates the load before another optimization is selected. The measurements remain emulator evidence, so any eventual performance promotion still requires physical PS3 confirmation.

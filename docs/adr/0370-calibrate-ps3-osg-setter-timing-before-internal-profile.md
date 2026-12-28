# ADR 0370: Calibrate PS3 OSG setter timing before internal profiling

## Status

Accepted from WP1288 RPCS3 evidence.

## Context

WP1283 attributed 13,534 microseconds of one diagnostic run's 15,003
microseconds of NiGeometry array overhead to 662 OSG array setter intervals.
Every interval used `std::chrono::steady_clock`, so the measurement needed an
in-run empty-clock control before treating the setter total as useful work.

## Decision

WP1288 adds one adjacent back-to-back `steady_clock` interval for every profiled
setter. The control uses the same clock and microsecond conversion as the setter
timer. It does not change assets, candidate selection, rendering, ownership, or
production policy.

Across the unchanged 42-sample, 184-geometry, 662-array corpus, the control
totaled 409 microseconds while the setter intervals totaled 15,926
microseconds. Subtracting the control leaves 15,517 microseconds, or 97.43% of
the measured setter total.

## Consequences

Clock sampling does not explain the setter dominance. The next diagnostic will
profile the pinned OSG setter internals: reference/binding assignment, list
growth, GL-object and bound invalidation, VertexArrayState dispatcher updates,
and vertex-buffer-object attachment. No batch or deferred-invalidation
optimization is accepted until that profile identifies a dominant subphase.

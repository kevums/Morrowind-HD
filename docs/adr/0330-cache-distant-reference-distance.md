# ADR-0330: Cache distant-reference squared distance through object paging

- Status: accepted for hardware performance comparison
- Date: 2026-09-02
- Work package: WP-1207

## Context

The WP1206 physical test confirmed functional 720p frame-packed output, fixed
HUD placement, and acceptable default depth, but reported very slow land and
distant-object loading plus unacceptable overall frame cadence.

The PS3-bounded distant-object path evaluated the same reference-to-viewpoint
squared distance when inserting a reference into its bounded heap, ranking the
collected references, repeatedly comparing them during sort, filtering by
minimum screen size, and filtering merged templates. The value is immutable for
one chunk build.

## Decision

Store the squared distance on each PS3-only `PagedCellRef` when the reference
enters the bounded collector, then reuse it for heap ordering, nearest ranking,
sort comparisons, size filtering, and merged-template filtering. Keep active
grid behavior unchanged. Add runtime counters that require exactly one distance
evaluation per collected distant reference and preserve the existing candidate
and accepted-instance totals.

## Consequences

The WP1207 RPCS3 run observed 1,518 collected references and exactly 1,518
distance evaluations across eight chunks. It retained 352 selected references,
238 examined references, 108 accepted instances, six world draws per eye, and
matching fixed UI in both eyes. The run kept 18,653,184 bytes available against
the 12 MiB floor.

This removes redundant PPU vector subtraction and squared-length work during
chunk construction without lowering distant-terrain or object coverage. RPCS3
does not establish a physical loading-time or frame-rate improvement, so v2.20
is a hardware A/B candidate rather than a performance acceptance claim.

## Revisit trigger

Revisit if hardware shows no measurable loading improvement, counters no longer
match collected references, object coverage changes, or profiling identifies
reference decoding, mesh realization, RSX submission, or stereo duplication as
the dominant remaining cost.

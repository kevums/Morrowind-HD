# ADR 0337: Bound program-permutation cache hits

## Status

Accepted for WP1215 validation.

## Context

The native OSG path resolves a finite shader-pack permutation before lowering
every terrain, water, sky, object, and shadow draw. The permutation cache held
only 256 entries, but every hit linearly scanned that array until it found the
matching `osg::Program`. This cost was repeated for both stereo eyes and grew
with the resident-program ordinal even though hot programs and their shader
signatures were stable.

The cache's existing signature validation is still required. A pointer-only
answer would make program mutation or an OpenMW hot-reload boundary unsafe.

## Decision

Add a 512-slot direct-mapped front index containing resident-array index plus
one. Hash the `osg::Program` pointer, then validate the selected entry with the
existing complete signature check before returning its mapping. A collision,
stale slot, or changed signature falls through to the authoritative occupied
prefix scan and updates the front slot after resolution.

Stop a miss scan at the first unoccupied entry. Entries are append-only between
`clear()` calls, so the cache maintains a populated-prefix invariant. `clear()`
empties both resident entries and the front index.

Expose lookup-slot and direct-hit counters through the opt-in WP1211 phase
timing marker. Production packages do not enable the timing sentinel.

## Consequences

- A validated hot hit examines one cache slot independent of resident count.
- Pointer collisions cannot select another program's mapping.
- Changed shader signatures still recompute in the existing entry.
- The front index costs 1024 bytes and performs no dynamic allocation.
- Program coverage, shader selection, draw order, and visual policy are
  unchanged.
- Physical frame-rate and loading effects remain unclaimed until measured on
  PS3 hardware.

# ADR 0263: Measure remaining `xbase_anim.kf` redundancy

## Context

WP-1086 reduced the first shared `xbase_anim.kf` cache miss by about 767 KB,
but the retained holder still grows by about 2.79 MB. Before changing animation
precision or adding indirection to the interpolation path, the remaining source
data needed an exact-content measurement.

## Decision

Add a reproducible host analyzer built against the already pinned nifly commit.
It reads the owned `xbase_anim.kf` without modifying it and emits aggregate
counts only. Compare exact binary32 bit patterns for constant tracks, complete
track duplicates, time-sequence duplicates, and global time/value dictionaries.

The file has 138,899 keys across 69 tracks. Its WP-1086 representation is about
2.66 MB, of which 2.13 MB belongs to 106,597 quaternion keys. There are no
constant linear tracks and no duplicate complete tracks. A shared global time
dictionary could save 256,682 bytes and a vector-value dictionary another
22,098 bytes. Quaternion values have 86,080 distinct bit-exact tuples, so their
required four-byte indices would make a dictionary larger than the inline
values. The combined theoretical exact saving is 278,780 bytes.

Do not add dictionary ownership and hot-path lookup for this relatively small
gain in this iteration. Retain source binary32 precision and use the result to
rule out simple key redundancy as the next large target. Measure the larger
retained growth between shared-animation readiness and the later office static
geometry allocation failures next.

## Consequences

This is a static measurement checkpoint, not a product fix. It prevents an
unproductive implementation branch while preserving a reproducible tool for
future animation files. No RPCS3 or hardware evidence is claimed. Populated
exterior, functional office, character creation, native-menu load, ordinary
single-player, physical-PS3 single-player, and TES3MP start-to-visible-world
remain open.

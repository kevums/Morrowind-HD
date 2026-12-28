# ADR 0223: Localize the exterior actor failure to NIF reader parsing

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1044
- Production target behavior changed: no

## Context

WP1043 localized the settled exterior TES3MP remote actor failure to the base
`Resource::KeyframeManager::get(baseKfPath)` call. WP1044 activated the
existing ordered keyframe-manager checkpoints only for the `xbase_anim` target
path when its diagnostic sentinel was present. A scope destructor emitted the
last checkpoint name during exception unwinding; the inherited WP1042 and
WP1043 observers independently retained the outer `std::bad_alloc` type and
parent call boundary.

The accepted trace recorded a cache miss, then completed holder allocation,
`NIFFile` allocation, `Nif::Reader` construction, and VFS stream acquisition.
It emitted `checkpoint:reader_parse_before` followed by
`exception:reader_parse_before`. `reader_parse_ready` was not reached. The
resolved operation is `Nif::Reader::parse(vfsStream)`.

The observer reported 4,694,016 bytes available both before and during its
unwind marker. The 786,432-byte reduction previously visible at the outer
WP1043 boundary therefore occurs later during propagation or cleanup, not
before the parser call. These values are diagnostic-instance observations, not
production thresholds.

## Decision

Classify the immediate failure boundary as NIF/KF stream parsing inside
`Nif::Reader::parse`. The object cache lookup, keyframe holder allocation,
`NIFFile` allocation, reader construction, and VFS stream acquisition are no
longer competing immediate causes.

Do not yet attribute the throw to header parsing, record allocation, record
payload decoding, reference resolution, or another internal reader substage.
WP1045 will add a target-scoped, behavior-preserving parser observer and
correlate its unwind marker with the inherited `std::bad_alloc`.

## Consequence

The next independently testable gap remains entirely inside emulator/static
evidence. No hardware package or hardware test is requested.

The automated RPCS3 visible-world diagnostic passed, but its frame is not
certified as visually correct and RPCS3 is not physical-PS3 evidence. Exterior
remote-actor native submission remains zero. Sustained TES3MP and the separate
single-player and TES3MP physical start-to-visible-world gates remain open.

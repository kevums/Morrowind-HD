# ADR 0224: Localize the exterior actor failure to the final NiKeyframeData read

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1045
- Production target behavior changed: no

## Context

WP1044 localized the settled exterior TES3MP remote actor failure to
`Nif::Reader::parse(vfsStream)` while loading the base animation file. WP1045
activated the existing ordered NIF-reader checkpoints only for the
`xbase_anim` target path when its diagnostic sentinel was present. A scope
destructor retained the last checkpoint, record index, declared record count,
and fixed-buffer record type during exception unwinding. The inherited
observers independently retained the parent boundary and outer
`std::bad_alloc`.

The accepted trace completed file hashing, NIF-stream construction, header and
record-count parsing, and record-container reservation. The file declares 104
records. Records 0 through 102 completed. Record 103 was identified and
allocated as `NiKeyframeData`, then emitted `checkpoint:record_read_before`
followed by `exception:record_read_before`. The final record did not reach
`record_read_ready`.

The file contains 34 `NiKeyframeData` records; the first 33 completed. The
observer reported 368,640 bytes available before the last record read and
237,568 bytes at unwind, a 131,072-byte reduction. These are
diagnostic-instance observations, not production thresholds.

## Decision

Classify the immediate failure boundary as the payload read for the final
`NiKeyframeData` record in the base `xbase_anim` KF file. General NIF header
handling, record-table handling, record allocation, the first 103 record
payloads, and the first 33 `NiKeyframeData` payloads are no longer competing
immediate causes.

Do not yet attribute the throw to rotation, translation, scale, or key-array
parsing inside `NiKeyframeData::read`. WP1046 will add a target-scoped,
behavior-preserving observer over that read path and correlate its unwind
marker with the inherited `std::bad_alloc`.

## Consequence

The next independently testable gap remains entirely inside emulator/static
evidence. No hardware package or hardware test is requested.

The automated RPCS3 visible-world diagnostic passed, but its frame is not
certified as visually correct and RPCS3 is not physical-PS3 evidence. Exterior
remote-actor native submission remains zero. Sustained TES3MP and the separate
single-player and TES3MP physical start-to-visible-world gates remain open.

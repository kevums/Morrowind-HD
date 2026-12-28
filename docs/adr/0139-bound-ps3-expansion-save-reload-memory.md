# ADR 0139: Bound PS3 expansion save/reload memory

## Status

Accepted on 2026-08-24 for WP-960.

## Context

WP-959 proved that an owner-linked 163-reference Tribunal interior can reach a
visible framebuffer in RPCS3 after bounding speculative cell materialization.
It did not prove that PS3 OpenMW can serialize and restore an expansion state.

The first WP-960 save exposed a distinct big-endian boundary: `ESMWriter`
wrote typed ESM3 values in host byte order. The save therefore carried invalid
record and subrecord sizes on PPU and could not be reopened. After typed values
were made explicitly little-endian, a screenshot traversal exposed stale raw
light pointers when nested cull traversal reused the same traversal number.
Later heavy-cell experiments showed that an optional save thumbnail, global-map
PNG restoration, and same-frame cleanup/load can each exceed the remaining
memory reserve even though the core save records are valid.

The 163-reference Reception Area remains the WP-959 capacity stress gate. It is
not an appropriate requirement that every save/load operation retain that
entire stress scene while reconstructing all state. WP-960 therefore answers
the independent persistence question in the already established owner-only
`Mournhold Temple` interior, entered from the ordinary shipwreck cabin.

## Decision

Write all arithmetic, enum, and supported array values through `ESMWriter` in
little-endian order. Serialize composite ESM3 fields through their typed scalar
members, including timestamps, form IDs, vectors, bounds, and TES3 header
version bits.

Give `LightManager` storage a generation counter. A `LightListCallback` must
rebuild its raw-pointer list when either the traversal number or the storage
generation changes, which keeps nested screenshot traversal from retaining
pointers into replaced light storage.

On PS3, retain three bounded low-memory fallbacks:

- below an 8 MiB reserve, omit the optional save thumbnail;
- below the same reserve, parse global-map state and markers but omit optional
  PNG overlay reconstruction; and
- split cleanup and load across frames below the reserve.

The accepted representative run had sufficient memory and exercised the full
thumbnail, global-map image, and same-frame load paths. The fallbacks remain
release-default safeguards, while per-record memory telemetry and the
transition/save/reload automation remain sentinel-gated diagnostics.

## Consequences

The exact owner-linked RPCS3 image starts in `Unknown Shipwreck, Cabin`, uses
the OpenMW console path to enter `Mournhold Temple`, writes a 34,974-byte save,
requests its exact path on a later frame, reconstructs the expansion cell, and
continues to an independently verified nonblack 1280x720 framebuffer. The
accepted trace contains no `std::bad_alloc`, fatal line, or `CELL_ENOMEM`.

This proves representative expansion transition and save/reload compatibility
in the shared OpenMW implementation. It does not prove ordinary controller
door travel, quest progression, sustained performance, or any physical PS3
gate. RPCS3 is implementation evidence, not physical PS3 proof.

No WP-960 hardware package is created and no hardware test is requested.
WP-955 remains the pending single-player physical start-to-visible-cabin gate.
TES3MP's physical start-to-visible-world gate remains separate because it adds
its session/network layer over the same engine, RSX, input, display, and content
implementation. No CECHA/B work is introduced.

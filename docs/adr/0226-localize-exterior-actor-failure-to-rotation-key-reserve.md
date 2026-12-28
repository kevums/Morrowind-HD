# ADR 0226: Localize the exterior actor failure to rotation-key reserve

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1047
- Production target behavior changed: no

## Context

WP1046 localized the settled exterior TES3MP remote-actor failure to a key-map
read inside `NiKeyframeData`. The first WP1047 observer traced only translation
maps. Its accepted run completed six translation maps and then failed in a
different `NiKeyframeData` record, so it disproved the assumption that the
current image necessarily failed in translation parsing.

WP1047 v2 generalized the same sentinel-gated, low-memory observer to rotation,
optional XYZ rotation, translation, and scale maps. It records ordered read,
header, interpolation, reserve, key-record, and completion boundaries without
changing parsing, allocation, cache, renderer, or production memory policy.

The first v2 runtime attempt published the synthetic peer while the local player
was still inside `Unknown Shipwreck, Cabin`. The actor rendered there, but that
result was rejected for the exterior question. The LAN anchor was therefore
extended with an exterior-confirmed mode that waits for cell `(16, 4)` before
publishing the peer. This removes the cabin/exterior timing race while preserving
the same actor payload and engine path.

## Decision

Accept RPCS3 evidence directory
`wp1047-owned-goty-tes3mp-key-map-read-substage-trace-rpcs3-0004` as the WP1047
diagnostic result. The exterior-confirmed run emits 188 ordered key-map records
across 24 scopes. Twenty-three scopes complete. The final and only incomplete
scope is rotation map 24:

- key count: 4,994;
- interpolation: linear;
- element size: 40 bytes;
- requested vector payload: 199,760 bytes;
- reported LV2 available memory before reserve: 237,568 bytes;
- nominal difference: 37,808 bytes;
- final marker: `reserve_before`;
- correlated parent exception: `std::bad_alloc`.

Classify the immediate failure boundary as
`std::vector<std::pair<float, KeyT<osg::Quat>>>::reserve(4994)` while reading the
exterior actor's base animation. The key-map header and interpolation value are
valid and no key record is read in the failing scope.

The fact that nominal available memory exceeds the requested element payload
supports heap fragmentation, allocator metadata/alignment overhead, or another
contiguous-allocation constraint. It does not prove the allocator's internal
cause, and the reported available figure is specific to this diagnostic image.

## Consequence

The next independently testable gap is a behavior-preserving way to shrink or
avoid this approximately 200 KiB contiguous rotation-key allocation under the
fragmented low-memory state. Removing `reserve` blindly is not accepted because
vector growth can increase peak/transient allocation pressure.

No hardware package or hardware test is requested. The accepted run is RPCS3
implementation evidence only. Exterior remote-actor native submission remains
zero, sustained TES3MP remains open, and single-player and TES3MP retain
separate open physical start-to-visible-world gates.

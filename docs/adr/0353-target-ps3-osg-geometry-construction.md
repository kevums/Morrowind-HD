# ADR 0353: Profile PS3 OSG geometry construction next

## Status

Accepted as the next renderer investigation. WP1232 is diagnostic only and does not produce a hardware update package.

## Context

WP1231 reduced median cold NIF time by 14.35% and the full distant resource chain by 9.98%. The remaining NIF-to-OSG graph conversion needed attribution before another behavior change.

WP1232 added temporary non-overlapping timers around property/state setup, geometry construction, controller setup, particles, extra/effect handling, and final graph metadata. Nested image time was subtracted from the property phase. The diagnostic used the unchanged 42-template exterior checkpoint.

## Findings

The run converted 376 nodes, 184 geometries, and 438 properties while retaining 108 distant instances and the 18,128,896-byte memory floor.

Of 71,967 microseconds of graph work excluding image loading:

- Geometry construction used 29,813 microseconds, or 41.43%.
- Property work excluding image loading used 21,266 microseconds, or 29.55%.
- Node/recursion and other residual work used 19,856 microseconds, or 27.59%.
- Controllers and finalization together used about 1.4%; particle, extra-data, and effect phases were zero for this corpus.

`meshes/x/ex_longboat02.nif` showed the same ordering: 5,855 microseconds geometry, 4,359 microseconds non-image property work, and 4,098 microseconds residual graph work.

## Decision

Profile the Morrowind `NiGeometry` construction path at finer boundaries before implementing the next optimization. Separate primitive-index copying, vertex/normal/color/UV array construction, drawable-property application, and remaining wrapper/attachment work. Preserve the existing geometry, material, texture, collision, and model-selection output.

Do not compare WP1232 absolute time directly with WP1231 because the per-node diagnostic timers add measurement overhead. Remove the WP1232 and WP1228 timing overlays after the run; retain only the accepted WP1231 production changes in the active source.

## Hardware boundary

This diagnosis is established in RPCS3. WP1214 has no software mouse; WP1216 remains the first cursor-enabled physical package and the prerequisite for resuming frame-packed 3D validation.

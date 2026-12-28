# ADR 0356: Measure model-local geometry-array content reuse

## Status

Accepted as the next diagnostic. WP1235 changes no production policy and creates no hardware update package.

## Context

WP1233 attributed 51.30% of measured `NiGeometry` construction to vertex, normal, color, and UV array work. WP1234 then rejected per-geometry UV-set sharing because all 184 measured geometries had exactly one UV binding. WP1235 split the array bucket by semantic and counted the underlying elements.

## Findings

Across 184 geometries, the run built 184 vertex arrays, 184 normal arrays, 110 color arrays, and 184 UV arrays. Vertex, normal, and UV streams each contained 12,243 elements; color contained 8,613. The source data copied into OSG arrays totals 529,584 bytes.

Of the 18,530 measured array microseconds:

- UV arrays used 5,594 microseconds, or 30.19%.
- Normal arrays used 4,910 microseconds, or 26.50%.
- Vertex arrays used 4,121 microseconds, or 22.24%.
- Color arrays used 3,077 microseconds, or 16.61%.
- Residual bookkeeping used 828 microseconds, or 4.47%.

The dominant `ex_longboat02` model again emphasized UV work: 1,518 of 4,213 array microseconds, or 36.03%.

## Decision

Before changing storage ownership or interleaving vertex formats, measure whether different geometries inside the same NIF contain byte-identical vertex, normal, color, or UV arrays. A diagnostic may hash by semantic and length but must confirm hash matches with byte equality. Report reusable arrays, elements, and bytes separately for each semantic.

Only consider immutable model-local sharing if the real corpus exposes material reuse. Preserve all values, bindings, geometry count, primitives, materials, model selection, water behavior, and stereo behavior. The WP1232, WP1233, WP1235, and WP1228 timing overlays are removed after diagnosis; WP1231 remains the active source baseline.

## Hardware boundary

RPCS3 establishes this code-path and correctness evidence, not physical frame-packed output. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.

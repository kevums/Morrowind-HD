# ADR 0335: Bypass repeated resident geometry description

## Status

Accepted for WP1213 and carried into WP1214.

## Context

WP1212 replaced most linear native-resource cache scans with validated direct-mapped front-cache hits. The lookup still happened after `describeGeometry`, however. For indexed geometry that description validates every index against the vertex count, so an already-resident mesh paid an O(index count) CPU walk on every draw and once per stereo eye.

The native geometry handle remains valid only while the geometry, primitive set, source arrays, and all five OSG modified counts match the resident entry. Draw-range and primitive-shape checks must also remain fail-closed.

## Decision

Probe the existing geometry front cache before full geometry description for ordinary geometry. A hit must validate:

- geometry, primitive, position, normal, texture-coordinate, and color pointers;
- position, normal, texture-coordinate, color, and primitive modified counts;
- finite vertex/count limits, per-vertex bindings, triangle mode, and instance count;
- the exact indexed or non-indexed primitive type and draw range; and
- a valid resident backend handle.

After those O(1) checks, reconstruct the lowering metadata needed by the draw packet and reuse the native handle. Do not repeat the per-index bounds loop. A collision, stale entry, diagnostic geometry, or validation failure retains the existing `describeGeometry` plus authoritative scan/upload path.

Count successful early hits as `geometryDescriptionBypasses` and include the per-phase delta in sentinel-gated WP1211 timing output.

## Consequences

Resident indexed draws no longer walk their complete index arrays for the second eye or later frames. Geometry mutation still invalidates through OSG modified counts, and draw-range/type drift falls back to full validation. No visual, culling, distance, shader, or stereo policy changes.

The optimization depends on the existing OSG contract that clients call `dirty()` when array or primitive contents change. This is already the contract used by the authoritative resident cache.

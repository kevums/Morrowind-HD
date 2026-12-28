# ADR 0359: Cache PS3 semantic texture types

## Status

Accepted for a repeat-tested production candidate. No hardware update package is created.

## Context

WP1237 isolated 24,021 microseconds of texture-property work after nested image loading in its run. WP1238 split the path more finely while preserving the same 42 templates, 108 distant instances, water path, stereo UI path, save read, and memory floor.

## Findings

WP1238 accounted for 184 texture properties, 184 texture attachments, and 184 semantic `TextureType` bindings. After subtracting 46,595 microseconds of image-manager work and 4,196 microseconds of path correction, the texturing remainder was 17,750 microseconds.

Measured setup slices were 2,860 microseconds for texture-object construction/configuration, 2,678 for texture binding, 2,681 for `TextureType` allocation and generic sharing, 1,644 for semantic-type binding, 741 for vector bookkeeping, 139 for clearing, and 178 for controller setup. The remaining 6,829 microseconds cover loop, dispatch, source-texture, and instrumentation overhead not separately classified.

Sharing `Texture2D` objects could attack the largest measured slice, but those objects carry mutable wrap and image state and interact with later OSG optimization. The almost-equal `TextureType` slice has a safer contract: the attribute contains only the semantic name, and the loader uses a fixed vocabulary such as `diffuseMap`, `normalMap`, and `emissiveMap`.

## Decision

Build a PS3-only production candidate that keeps one immutable `TextureType` pointer for each known semantic name. Use the existing generic `shareAttribute` path as a fallback for unknown names. This preserves pointer identity and semantics while avoiding repeated allocation, mutex acquisition, and ordered-set comparison for the common path.

Benchmark the candidate against the clean WP1231 baseline with the same corpus and correctness gates. Retain it only on repeatable, quality-neutral evidence.

## Hardware boundary

RPCS3 establishes code-path and correctness evidence, not physical frame-packed presentation. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo testing.

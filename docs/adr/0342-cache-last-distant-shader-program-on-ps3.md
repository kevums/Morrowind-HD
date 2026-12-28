# ADR 0342: Cache the last distant shader program on PS3

## Status

Accepted for the PS3 distant-template path.

## Context

WP1220 measured 184 program requests across 42 cold distant templates. Every non-empty template resolved exactly one unique `osg::Program`, while shader-manager program lookup consumed 135,270 microseconds, or 53.54 percent of total visitor time.

## Decision

For PS3 distant-template visitors only, retain the last shader prefix, exact define map, and resolved program. A hit requires equality of both the prefix and the complete define map. Misses continue through `ShaderManager::getProgram`, then replace the local entry.

The visitor is created per template, so the cache cannot leak state between models. The program template and shader-manager configuration remain constant during one synchronous traversal. The same `osg::Program` object is installed on each matching drawable, preserving the native finite-shader-pack identity and all uniforms and state-set work.

## Consequences

The RPCS3 comparison hit 143 of 184 exact program requests. It reduced aggregate ShaderVisitor time from 252,671 to 136,377 microseconds (46.03 percent), program lookup from 135,270 to 37,844 microseconds (72.02 percent), and total cold-template time from 745,387 to 572,380 microseconds (23.21 percent).

The route retained 108 distant instances, 473 left-eye and 445 right-eye world draws, identical fixed-UI stereo counts, successful direct save read, and zero fatal lines. The source optimization is promoted; a new hardware package remains gated on physical confirmation of the separate WP1216 cursor candidate.

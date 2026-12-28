# ADR 0192: Rule out RSX depth compare as the cloud visibility blocker

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1013
- Production behavior changed: no

## Context

WP1010 proved that the pre-cloud Z24S8 surface is entirely max clear, and
WP1012 proved that the live cloud fragment depth is strictly below 1.0. The
requested `LEQUAL` state nevertheless produced no production cloud pixels, so
the remaining depth hypothesis was incorrect live RSX comparison behavior.

## Decision

Keep the exact pass-2 cloud geometry, indices, vertex program, MVP, viewport,
texture binding, and surface. In a single release-disabled submit, draw seven
non-overlapping screen bands with an opaque magenta fragment and depth
functions `NEVER`, `LESS`, `EQUAL`, `LEQUAL`, `GREATER`, `GEQUAL`, and
`ALWAYS`. Disable depth writes, culling, and blending for all bands.

The accepted readback contains 55,160 exact new magenta pixels under `LESS`,
56,052 under `LEQUAL`, and 53,779 under `ALWAYS`. `NEVER`, `EQUAL`, `GREATER`,
and `GEQUAL` contain zero changed pixels. The control contains no exact
magenta. This is the expected classification for strictly sub-one fragment
depth against a max-clear surface.

## Consequence

RSX honors the requested comparison functions, and the live cloud geometry
passes `LEQUAL`. Depth, culling, geometry, and rasterization are no longer
causal candidates. The next diagnostic must retain the production sky fragment
program and texture while crossing depth enabled/disabled with blending
enabled/disabled in one submit. This will separate fragment/depth interaction
from transparent blend output before any production repair is selected.

RPCS3 remains implementation evidence only. WP1013 creates no hardware package
or hardware-test request.

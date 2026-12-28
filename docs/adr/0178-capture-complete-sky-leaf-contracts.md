# ADR 0178: Capture complete sky leaf contracts before repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-999
- Production behavior changed: no

## Context

WP998 proved a stable three-leaf rejection order: one `MissingTexCoords`
followed by two `BlendingEnabled` failures. Bypassing those checks serially
would not expose the later texture, shader, depth, and resource boundaries in
one iteration.

## Decision

Before bridge validation, capture one record for each unique sky geometry.
Record its arrays, primitives, resolved texture/image, exact finite-program
mapping, blend/depth/cull state, viewport/scissor, material, and texture
matrix. Gate the trace behind release-disabled sentinel
`wp999-sky-leaf-contract.enabled`; do not change extraction or rendering.

## Result

RPCS3 completes the ordinary cabin-to-exterior route in 359.983 seconds with
11 post-transition world draws, 683501 nonblack world-region pixels, no fatal
line, and no Cell ENOMEM. The formal verifier passes 13/13 gates.

Three logical leaves resolve to two unique geometries. Both use exact OpenMW
program hash `3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a`,
which is currently `UnknownPermutation`. Both require
`SRC_ALPHA,ONE_MINUS_SRC_ALPHA`, depth `LEQUAL`, and disabled depth writes.
The 32-vertex atmosphere geometry has a valid 1x1 RGBA texture but no UVs; the
65-vertex cloud geometry has 65 UVs and a 512x512 BGRA texture. Both are
indexed triangles with per-vertex normals and colors.

## Consequence

WP1000 must add one exact finite sky permutation, preserve alpha/depth raster
state, and allow zero UVs only for the 1x1-textured sky contract by lowering
constant `(0,0)` coordinates. It must remain fail-closed outside the sky route
and validate submission in RPCS3 before any physical package is considered.

RPCS3 is implementation evidence only. WP999 creates no hardware package or
request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.

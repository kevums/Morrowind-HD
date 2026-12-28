# ADR 0277: Route bounded simple water through native RSX

## Decision

Use OpenMW's simple water material on PS3 and keep reflections, refractions,
ripples, and the shader-water path disabled for this bounded implementation.
Convert the generated 40x40 quad grid to indexed triangles, expand its normal
to per-vertex binding, remove its drawable callback, and route its named state
through `OpenMWPS3WorldBin`. Permit alpha blending with read-only depth only
for this named water contract.

Retain the implementation because it removes a real native-bridge omission,
is accepted by the existing `world_lit` permutation, and does not regress the
bounded terrain/atmosphere scene. Reject the narrower hypothesis that absent
water submission alone caused the pale opening in the current panorama.

## Evidence

Two RPCS3 runs repeat one 6,400-vertex/9,600-index water geometry record, one
native-bin route record, and one exact program mapping. Program SHA-256
`99b24394b9a2c70a688fe202f4397baaf37743c25c493a53acc7d4c0941d52f2`
maps to `world_lit` and is accepted downstream in both runs. Both retain the
WP1112 3x3 terrain-ring gate, 469 world draws, and no fatal, `std::bad_alloc`,
or Cell ENOMEM event. Average simulated frame rate is 37.69 and 38.48 FPS,
versus 33.52 and 35.31 FPS in WP1112.

The pale opening still contains 5,719 and 5,776 exact off-white pixels. The
next independently testable gap is therefore stationary local scenery
settling: the current queue stops after the player moves less than 256 units,
even when nearby buildings and foliage remain dormant.

This is RPCS3 implementation evidence only. It does not establish correct
water appearance, broad-world completion, foliage, clean session exit, or
behavior on a physical PS3. No WP1113 hardware package is created or
requested.

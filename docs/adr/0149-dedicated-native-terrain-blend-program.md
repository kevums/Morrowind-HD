# ADR 0149: Lower the first terrain blend layer through a dedicated native program

## Status

Accepted for WP970 on 2026-08-24.

## Context

WP969 established the exact first non-base terrain-layer boundary without
submitting it: OpenMW permutation SHA-256
`a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8`,
diffuse texture unit 0, blend-map texture unit 1, additive `SRC_ALPHA, ONE`,
and depth `EQUAL`.  The resource sink deliberately stopped every one of those
draws because the native backend had neither a finite program nor a second
texture-resource contract.

The ordinary cabin-door exterior route contains 33 terrain-blend leaves.  Only
the first non-base layer in each terrain tile carries the reviewed identity;
later layers retain their ordinary state and must not be treated as equivalent.

## Decision

WP970 appends a `TerrainBlend` program to the finite catalog without changing
existing program identifiers.  It is keyed only by the WP969 hash.  The
dedicated vertex and fragment programs retain the reviewed finite lighting and
linear-fog vocabulary, use distinct diffuse and blend-map texture matrices,
and produce fragment alpha from the blend map for the fixed additive pass.

The resolved draw and native packet now carry two independently owned textures,
sampler descriptions, and texture matrices.  The resource sink accepts the
program only when the live route has exactly units 0 and 1, additive blending,
depth test and write with `EQUAL`, and no alpha-test or shadow bindings.  The
RSX backend repeats those checks, binds both textures, selects
`SRC_ALPHA, ONE`, submits the draw, and restores blending afterward.  Any
different shader hash, texture mask, raster contract, or unsupported terrain
layer remains fail-closed.

## Evidence

The Cell shader-pack probe in
`reports/runtime/wp970-shader-registry-rpcs3-0004` accepts eight programs and
fourteen artifacts with a pinned pack hash of `0x66fd3ec09b48b16a` and rejects
an unknown program identifier.

The accepted owner-only runtime evidence is
`reports/runtime/wp970-terrain-blend-native-rpcs3-0001`.  Its independent
verifier observes:

- the exact WP970 configuration and program markers;
- 33 terrain-blend leaves, of which 17 non-selected leaves reject at the
  bridge and one selected leaf remains rejected by the finite mapper;
- 15 exact terrain-blend resource visits and 15 RSX submissions, with the
  two-texture, additive, depth-equal contract intact;
- all 16 terrain-base leaves still submitted;
- ordinary controller activation of the shipwreck-cabin door to exterior cell
  `(16,4)`, 18 post-transition world draws, and an independently verified
  1280x720 framebuffer; and
- no fatal, `std::bad_alloc`, or `ENOMEM` diagnostic.

The accepted framebuffer SHA-256 is
`766e48e5b3b2edb36011349185280484cb3fc2cf64e3afce5250833b238fb087`.
Visual inspection still shows large black areas, a pale clear field, and
severely malformed or stretched exterior geometry.  The evidence proves the
finite two-texture submission contract; it does not prove correct terrain
appearance, scenery, sky, lighting, or a completed visible-world experience.

RPCS3 is implementation evidence only, never physical PS3 proof.  WP970
creates no hardware package and requests no hardware test.  Single-player
physical start-to-visible-world remains pending on WP955 v1.84.  TES3MP's
physical start-to-visible-world gate remains independently open over the same
shared engine infrastructure plus its extra session/network layer.  CECHA/B
remains deferred.

## Consequences

The first reviewed terrain-blend permutation is no longer an artificial
resource-boundary gap.  Later terrain layers remain deliberately unsupported,
and correct exterior rendering remains open.  The next independent diagnostic
should isolate malformed ordinary geometry at the vertex/index/transform
boundary before adding more scenery or environment permutations.

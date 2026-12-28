# ADR 0148: Capture the exact first terrain blend-layer contract fail-closed

## Status

Accepted for WP969 on 2026-08-24.

## Context

WP968 submits all 16 opaque terrain-base leaves through a dedicated native
program, while all 33 later terrain leaves stop at the bridge because OpenMW
enables blending.  Implementing those leaves from the generic `terrain.frag`
source alone would not establish which live shader permutation, texture units,
blend factors, or depth comparison the owned exterior actually uses.

The reviewed OpenMW material path binds diffuse texture unit 0 and blend-map
texture unit 1 for every non-base terrain layer.  It uses
`SRC_ALPHA, ONE` composition and depth `EQUAL`; the fragment alpha is diffuse
texture alpha multiplied by blend-map alpha.  This contract was not
representable at the native bridge because `EQUAL` and additive terrain state
were rejected before finite shader mapping.

## Decision

WP969 adds an opt-in state-set identity for only the first non-base layer when
`wp969-terrain-blend-contract.enabled` is present.  The bridge accepts that
identity only when all of these live properties are exact:

- blending is enabled with source `SRC_ALPHA` and destination `ONE`;
- depth comparison is `EQUAL`;
- diffuse texture unit 0 and blend-map texture unit 1 are both active; and
- the route remains classified as terrain blend.

`DepthCompare::Equal` is carried through the resolved record, capture replay,
and RSX depth-function vocabulary without changing existing enum values.  The
resolved draw also retains additive blend mode.  All ordinary blend leaves
continue to reject at the bridge.

This iteration does not add a finite terrain-blend program.  The selected draw
reaches the finite mapper, which records the exact OpenMW shader hash, then
rejects `UnknownPermutation`.  A separate resource-sink guard rejects every
terrain-blend route even if a catalog entry accidentally matches, so no blend
draw can reach RSX until the dedicated program and unit-1 resource contract are
reviewed together.

## Evidence

The accepted owner-only RPCS3 evidence is
`reports/runtime/wp969-terrain-blend-contract-rpcs3-0003`.  The formal verifier
observes:

- exact OpenMW permutation SHA-256
  `a7ac1be9a3c29bd93c0adb61c644bbc062f09b348e9b51810f511013c738b6e8`;
- 33 terrain-blend leaves: 16 selected leaves emitted to the mapper and 17
  ordinary leaves rejected at the bridge;
- 16 `UnknownPermutation` rejections with active units `0x3`, additive blend
  mode, and depth `EQUAL`;
- zero terrain-blend resource visits and zero RSX submissions, while all 16
  accepted WP968 base leaves still submit;
- ordinary controller activation of the shipwreck-cabin door to exterior cell
  `(16,4)`, 18 post-transition world draws, and a valid 1280x720 framebuffer;
  and
- no fatal, `std::bad_alloc`, or `ENOMEM` diagnostic.

The accepted framebuffer SHA-256 is
`091b2bb97e3afcdc11ab2be8ebb62607d098b2a1dab34568c6a055f33b77e4f1`.
Visual inspection still shows large black areas and severely malformed or
warped exterior geometry.  The frame proves the route remained operational;
it does not prove correct terrain, scenery, or sky.

RPCS3 is implementation evidence only, never physical PS3 proof.  WP969
creates no hardware package and requests no hardware test.  Single-player
physical start-to-visible-world remains pending on WP955 v1.84.  TES3MP's
physical start-to-visible-world gate remains independently open over the same
shared engine infrastructure plus its extra session/network layer.  CECHA/B
remains deferred.

## Consequences

WP970 can key a dedicated terrain-blend program to the captured hash, lower the
unit-1 blend map as an explicit second texture resource, and require additive
`SRC_ALPHA, ONE` plus depth `EQUAL` at both resource and RSX boundaries.  It
must keep every additional blend permutation fail-closed.  Malformed ordinary
geometry, intermittent clear/band symptoms, correct sky/terrain appearance,
performance, and both physical visible-world gates remain separate open work.

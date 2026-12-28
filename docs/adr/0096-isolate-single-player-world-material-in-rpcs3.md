# ADR 0096: Isolate single-player world material in RPCS3

## Context

WP-903 proved that seven stable ordinary single-player `WorldLit` draws have no
RGB framebuffer contribution in the accepted RPCS3 observation. The HUD,
owner-content cell, native-world handoff, readback, and presentation path were
all active. The next gap was to distinguish source texture/material/lighting
from geometry, transforms, projection, and raster state.

## Decision

Add an opt-in diagnostic selected by
`/app_home/openmw/wp904-single-player-world-diagnostic-material.enabled`.
For every single-player `WorldLit` draw, retain real geometry, model-view,
projection, depth, culling, winding, alpha state, viewport, and scissor. Replace
the source texture with the established one-pixel white diagnostic texture and
replace source material and lighting dependence with the established emissive
magenta material.

Reuse WP903's eight-frame stability wait and adjacent present-versus-suppressed
readbacks. Emit a separate marker proving that every present draw used the
diagnostic material, every draw retained real raster state, no source texture
or source material was preserved, and the diagnostic texture uploaded.

The WP904 verifier uses WP903's bounded framebuffer rules but never maps a
diagnostic result to ordinary visibility.

## Evidence

`reports/runtime/wp904-owned-goty-single-player-world-diagnostic-rpcs3-0001`
is the accepted controlled result:

- single-player selection, owner-backed GOTY content, cell activation,
  native-world handoff, readback, presentation, and 300-second engine-loop
  survival passed with zero fatal lines;
- the stable present frame submitted 7 diagnostic `WorldLit` draws;
- all 7 draws preserved real raster state;
- 0 draws preserved source texture or source material, and the diagnostic
  white texture uploaded once;
- the adjacent frame suppressed all 7 draws with stable first sequence 0 and
  projection hash `11a107ac15cb05cb`;
- both 1280 by 720 RGB images had SHA-256
  `18594232ef079db2921b687f993ed4781694f8ddb3197dab093ae477963d3177`;
- differing pixels and RGB absolute delta were both zero.

The runner correctly exits with the diagnostic visibility gate open. The exact
zero is a decisive negative isolation result.

## Consequences and boundary

Replacing source texture, material, and lighting dependence does not recover
single-player world pixels while real raster state is retained. Those fragment
inputs are therefore not sufficient to explain the black owner-world in this
observation.

The next independently testable isolation should retain real geometry and
transforms but also replace depth, culling, and alpha state with the established
diagnostic raster state. A visible result would implicate source raster/depth;
another exact zero would move the gap toward geometry/transforms/projection or
their viewport handoff.

This is RPCS3 implementation evidence only. The separate TES3MP RPCS3 gate
remains passed, while both physical PS3 visible-world gates remain open. No
WP904 hardware package or request is created, and frozen WP891 v1.71 remains
the pending physical target.

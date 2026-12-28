# ADR 0183: Classify cloud raster candidates before front-face repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1004
- Production behavior changed: no

## Context

WP1003 proved that the submitted cloud draw has source alpha, vertex alpha,
finite UVs, and 21 triangles intersecting the visible clip region. It did not
establish whether any of those triangles survive the live front-face and cull
rule before depth, sampling, and blending.

## Decision

Add a release-disabled `wp1004-cloud-raster-candidates.enabled` sentinel. For
one post-backend pass 2 draw, homogeneously clip every triangle while carrying
vertex alpha, calculate polygon winding after the exact negative-Y viewport
transform used by `submitSky`, and apply the packet's resolved front winding
and cull mode. Record visible, front/back, culled, and alpha-bearing raster-
candidate counts without changing RSX state.

## Result

The full Cell image retains all 640 imports, all 33 host tests pass, and the
formal verifier passes 10/10 gates. The ordinary cabin-to-exterior route reaches
grid `(16,4)`, presents 11 post-transition world draws, and records no fatal or
Cell ENOMEM line.

The cloud packet resolves to back-face culling with counter-clockwise fronts.
All 21 clip-surviving triangles have clockwise RSX window-space winding; none
is degenerate. Every triangle is classified back-facing and culled, producing
zero raster candidates. All 21 have alpha support before culling.

## Consequence

The current cloud draw cannot reach depth testing, texture sampling, or blend
output. `submitSky` uses a negative Y viewport scale but forwards the OSG front
winding unchanged, which reverses the live cloud front-face classification.
WP1005 should use one EBOOT and paired stages to test negative-Y front-face
compensation against the unchanged control, then compare raster candidates and
framebuffer pixels before adopting a production repair.

RPCS3 remains implementation evidence only. WP1004 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.

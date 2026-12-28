# ADR 0092: Isolate WorldLit raster state with real actor geometry

## Context

WP-898 proved that updated TES3MP actor geometry and transforms can change RSX
framebuffer pixels when a white texture and emissive magenta material are used
and depth, culling, and alpha testing are disabled. That result did not identify
which diagnostic override made the actor visible. A later global winding
hypothesis produced no framebuffer change and was rejected.

The next useful split is between raster state and texture/material/lighting.
This split must retain real owner-backed actor geometry, the stock protocol
lifecycle, and adjacent actor-present/actor-suppressed captures.

## Decision

Add a second, independent diagnostic flag to the resolved draw. With the
WP-900 sentinel present, the existing white texture and emissive magenta
material remain, but depth test/write, cull mode, front winding, alpha test,
and alpha reference are copied from the real OSG draw without alteration.

Keep the WP-898 default unchanged. Record the number of highlighted actor draws
that preserved raster state in the actor-update marker. Classify the adjacent
frame difference with a verifier that accepts a bounded actor shape clipped by
the top or bottom framebuffer edge; this is necessary because the observed
actor reaches the bottom scanline.

## Evidence

Attempt 0001 produced 57,396 differing pixels but was rejected because the
stock anchor reported a connection loss instead of a clean end. Attempt 0002,
under `reports/runtime/wp900-owned-goty-remote-actor-raster-state-rpcs3-0002`,
passed every independent control:

- stock anchor connect, transform/stat update, and clean disconnect;
- remote actor creation, 53 interpolated frames, update, render, and deletion;
- 21 updated WorldLit draws with resolved raster state preserved;
- stable draw sequence and projection hash across adjacent captures;
- zero fatal lines and preservation of the existing TES3MP server;
- 55,629 differing pixels in a 230 by 438 bounding box at x=528, y=282;
- a bounded 6.04% frame difference, 26,414 pixels in the upper 540 lines,
  and a bottom-edge-clipped localization classification.

## Consequences and boundary

Resolved depth, culling, winding, and alpha state do not eliminate the actor
when the diagnostic texture/material is retained. Raster state is therefore
not the remaining blocker as a group for this real-geometry case.

The source texture and normal material/lighting are still overridden, so
ordinary textured WorldLit visibility remains open. The next split should
retain the real source texture while keeping the diagnostic emissive material
and resolved raster state.

This is RPCS3 implementation evidence only. It does not prove visible geometry,
playability, or scanout on physical PS3 for either single-player or TES3MP. No
WP-900 hardware package or hardware request is created, and WP-891 v1.71 stays
frozen pending Kevin's physical result.

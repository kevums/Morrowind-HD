# ADR 0093: Isolate WorldLit source texture with real actor geometry

## Context

WP-900 proved that resolved depth, culling, winding, and alpha state do not
eliminate the real updated TES3MP actor while a diagnostic white texture and
emissive magenta material are retained. The next split must distinguish the
actor's real texture upload and sampling path from its ordinary material and
lighting response without changing geometry, transforms, or raster state.

## Decision

Add a third independent diagnostic flag to the resolved draw. When the WP-901
sentinel is present, retain the actor's resolved base texture and sampler state
instead of replacing it with the WP-898 one-pixel white texture. Continue to
use the diagnostic emissive magenta material and the WP-900 resolved raster
state. Record both real-source-texture draws and diagnostic texture uploads in
the update marker.

Use the same stock protocol lifecycle and adjacent actor-present versus
actor-suppressed readbacks. Accept either a localized actor difference or an
exact elimination as a decisive result; reject a broad or otherwise ambiguous
framebuffer change.

## Evidence

The static-interpreter RPCS3 run under
`reports/runtime/wp901-owned-goty-remote-actor-source-texture-rpcs3-0001`
passed the independent WP-901 gate:

- stock anchor connection, transform/stat update, and clean disconnect passed;
- remote actor creation, 59 interpolated frames, update, render, and deletion
  passed;
- 21 updated WorldLit draws retained resolved raster state and the real source
  texture, with zero diagnostic white-texture uploads;
- draw sequence 7 and projection hash `11a107ac15cb05cb` were stable across the
  adjacent captures;
- the existing TES3MP server was preserved, the process survived the 300-second
  grace period, and no fatal line was emitted;
- 55,643 pixels differed in a 228 by 438 bottom-edge-clipped bounding box at
  x=529, y=282, including 26,446 pixels in the upper 540 scanlines.

The inherited WP-898 gate reports failure by design because it requires one
diagnostic white-texture upload and does not accept a bottom-clipped bounding
box. WP-901 independently requires zero such uploads, positive source-texture
draws, resolved-raster draws, all lifecycle/readback controls, and its
edge-aware classification.

## Consequences and boundary

The real source texture upload, sampler, and WorldLit texture sampling path do
not eliminate this actor when the diagnostic emissive material remains. Source
texture handling is therefore not the remaining blocker for this controlled
case.

Ordinary material constants and ordinary lighting response remain open. The
next split should retain the real material while supplying bounded diagnostic
ambient lighting, before restoring the ordinary light response.

This is RPCS3 implementation evidence only. It does not prove visible geometry,
playability, or scanout on physical PS3 for either single-player or TES3MP. No
WP-901 hardware package or hardware request is created, and WP-891 v1.71 stays
frozen pending Kevin's physical result.

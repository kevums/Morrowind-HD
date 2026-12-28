# ADR 0016: Canonical shadow frame-texture handoff

- Status: accepted for the WP-130 live-world route
- Date: 2026-08-13
- Work package: WP-130G

## Context

WP-130F proved that every live Census Office world draw binds a diffuse image
plus three shadow texture units, but it stopped before native submission. The
desktop unit numbers are allocated from the top of OpenMW's reported texture
range and therefore are not suitable PS3 sampler-slot identities. The cascade
textures are frame-owned render targets, not immutable images that can pass
through the existing decoded-image residency cache.

OpenMW also mutates its view-dependent shadow receiver `StateSet` after the
scene was culled. The sampler uniforms are visible through OSG's resolved
state, while `shadowSpaceMatrix0..2` are late per-view values. Reading a cached
uniform stack cannot recover those matrices safely.

## Decision

Represent the shadow dependency in three layers:

1. `ResolvedDraw` records each cascade's desktop source unit, OSG texture
   identity, and matrix, plus independent resolution masks;
2. `NativeFrameTextureRequest` converts it to the canonical role
   `ShadowCascade` and role indices 0, 1, and 2, discarding desktop sampler
   numbering at the backend boundary; and
3. `NativeDrawPacket` carries three native handles and three 4x4 matrices in
   canonical cascade order.

The backend owns the producer-to-consumer registry. An unregistered frame
texture returns the invalid handle and produces a nonfatal
`UnresolvedFrameTexture` skip. Duplicate/unclassified units, missing matrices,
or texture-mask mismatches produce `UnsupportedAuxiliaryTextures`. Immutable
geometry and diffuse residency can remain warm across either skip.

For the live host probe, intercept the late `StateSet::addUniform` call and
publish only `shadowSpaceMatrix0..2` into the mono capture callback. The source
overlay performs the same publication directly from
`MWShadowTechnique::prepareStateSetForRenderingShadow`. This publication seam
is capture instrumentation, not the eventual stereo frame graph; a PS3
implementation must keep the matrices and target handles per view and frame.

The host recorder adopts observed OSG texture identities into a fixed 16-entry
table so the complete packet path can be exercised without claiming RSX
allocation or shadow-map contents.

## Consequences

- All 721 live Census Office world draws submit to the recording backend as
  721 canonical packets totaling 44,351 triangles.
- All three sampler, texture, and matrix slots resolve on every draw, producing
  2,163 successful frame-texture lookups and no resource rejection.
- The tested interior uses one shared fallback texture identity for all three
  roles, so only one unique host frame texture is adopted. This is not evidence
  for three rendered depth cascades.
- Desktop units 29–31 never leak into the native sampler-slot contract; they
  remain source provenance used to validate complete coverage.
- A real native backend can reject a missing producer registration without
  aborting unrelated draw extraction.

## Revisit trigger

Replace mono capture publication with a bounded per-view/per-frame registry
when the PS3 shadow producer exists. Validate three distinct depth targets in
an outdoor capture with indoor shadows disabled as a confounder, then bind the
canonical handles to the offline `world_lit` fragment program and verify depth
comparison direction and bias in RPCS3.

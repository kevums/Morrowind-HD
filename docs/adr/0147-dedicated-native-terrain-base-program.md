# ADR 0147: Lower the exact opaque terrain base through a dedicated RSX program

## Status

Accepted for WP968 on 2026-08-24.

## Context

WP967 proved that the first exterior frame contains 16 terrain-base leaves and
33 terrain-blend leaves, but every terrain leaf was rejected before native
resource submission because OpenMW enabled blending on every pass.  A first
WP968 diagnostic disabled blending and the blend map only on the base pass.  It
allowed all 16 base leaves through extraction, then localized the next boundary
to `UnknownPermutation` for the exact OpenMW shader hash
`0be5581e01d72c4b36d1792ab7f8d94356ab20d9634c852a5f632fa6bbb0d180`.

That terrain permutation is not an alias of the existing `world_lit` program.
It fixes `colorMode=AmbientAndDiffuse`, so terrain vertex color supplies both
ambient and diffuse material terms.  Its opaque base output ignores diffuse-map
alpha.  Blend-map, normal-map, specular-map, parallax, shadows, radial fog,
exponential fog, and reverse-Z are absent.  Treating it as an ordinary world
program would lose those reviewed semantics and make later blend-layer work
harder to bound.

## Decision

WP968 adds a seventh finite program, `TerrainBase`, keyed only by the captured
hash.  Its dedicated Cg vertex/fragment pair implements:

- unit-0 diffuse RGB sampling and opaque vertex alpha;
- vertex-color ambient-and-diffuse material behavior;
- material emission/specular plus the bounded directional and point-light
  inputs already lowered by the native world bridge;
- linear view-space fog; and
- no alpha test, blending, blend map, or shadow sampling.

The RSX backend validates those restrictions again before drawing.  It owns one
terrain fragment microcode copy per retirement epoch so fog constants can be
CPU-patched without mutating microcode still referenced by an in-flight frame.
All other programs and unknown terrain permutations remain fail-closed.

The embedded shader registry is extended in lockstep to seven programs and 12
unique artifacts; ripple programs use their shifted catalog entries rather
than inheriting terrain metadata.  The native capture replay accepts the same
restricted terrain program with zero shadow textures and alpha test disabled.

The diagnostic OpenMW material override remains opt-in via
`wp968-terrain-base-opaque.enabled`: only the first pass has `GL_BLEND` forced
off and its blend-map define removed.  All later terrain layers retain their
original OpenMW configuration and continue to be rejected until their exact
blend-map and composition semantics are implemented.

## Evidence

The accepted owner-only RPCS3 evidence is
`reports/runtime/wp968-terrain-base-opaque-rpcs3-0004`.  The independent WP968
verifier pins the exact EBOOT and framebuffer and observes:

- 16 base leaves visited, zero rejected, and 16 draws emitted;
- zero program rejections, 16 resource visits, and 16 RSX submissions;
- the dedicated `terrain_base` native marker;
- all 33 blend leaves rejected with reason 20 and zero blend submissions;
- the ordinary controller `A_Activate` cabin-door transition to `(16,4)`, at
  least 18 post-transition world draws, and a valid 1280x720 framebuffer; and
- no fatal, `std::bad_alloc`, or `ENOMEM` diagnostic.

The accepted framebuffer hash is
`8b0ffd6213279d68afe512970aea0b6cca94221e811777e20a07414f8f9954b4`.
Visual inspection still shows large black and malformed exterior geometry.
WP968 therefore proves exact native terrain-base submission, not correct or
complete exterior rendering and not that the terrain is visibly shaded as
intended.

The standalone Cell registry marker reports seven programs, 12 artifacts,
21,824 embedded bytes, unknown-permutation rejection, and exact FNV-1a hash
`0xad1ad8478faec28b` in
`reports/runtime/wp968-shader-registry-census-rpcs3-0003`.  The expanded pack
passed before that legacy all-in-one probe later timed out inside its unrelated
`legacy_gl_sink` stress stage; no full-probe pass is claimed.  Relinking the
game after the registry/replay review produced the same stripped linked-ELF
SHA-256 as v4, so the accepted v4 terrain runtime remains byte-identical.

RPCS3 is implementation evidence only, never physical PS3 proof.  WP968 creates
no hardware package and requests no hardware test.  Single-player physical
start-to-visible-world remains pending on WP955 v1.84.  TES3MP's physical
start-to-visible-world gate remains independently open over the same shared
OpenMW engine, RSX, input, display, and content implementation plus its extra
session/network layer.  No CECHA/B work is authorized by this decision.

## Consequences

WP969 can independently capture and lower the first exact terrain blend-layer
permutation, unit-1 blend map, and OpenMW `SRC_ALPHA/ZERO` then
`SRC_ALPHA/ONE` composition while retaining a zero-submission fail-closed gate
for every unreviewed blend case.  Malformed ordinary geometry, intermittent
clear/banding symptoms, complete sky/terrain appearance, performance, physical
behavior, and both physical visible-world gates remain separate open work.

# ADR 0197: Preserve cloud shading until fragment inputs are measured

- Status: accepted static and existing-evidence audit
- Date: 2026-08-25
- Work package: WP-1018
- Production behavior changed: no

## Context

WP1017 proved that one ordinary repaired cloud draw changes exactly 5,346
framebuffer pixels, but every changed pixel differs by only `(0,-1,-1)`. Before
changing shader, texture, opacity, or blend behavior, the source contract had to
be compared with OpenMW and OpenMW-VR.

## Decision

Preserve the production cloud path. Its pass-2 fragment equation is
semantically identical to both reference implementations: it samples the bound
cloud texture, modulates RGB by material emission, mixes RGB with fog by
interpolated vertex alpha, multiplies sampled alpha by interpolated vertex alpha
and sky opacity, then uses source-alpha blending.

The 512x512 BGRA texture is not empty or globally transparent: all 262,144
texels have nonzero alpha, the range is 4..254, and normalized mean alpha is
approximately 0.737618. Sky opacity is 1.0, material emission is near white,
and vertex alpha spans 0.0..1.0 with 49 of 65 vertices nonzero.

These global values rule out an empty texture, zero opacity, dark emission, and
a port-specific cloud equation. They do not reveal the sampled texture values
or interpolated vertex alpha at the fragments that passed depth. Therefore the
one-level contrast is not yet explained and no production shader or blend
change is justified.

## Consequence

WP1019 will use one release-disabled RPCS3 diagnostic atlas to measure sampled
texture RGB/alpha, interpolated `passColor.a`, and production pre-blend output
for the ordinary repaired cloud geometry. It will not alter the production
repair or request hardware testing.

RPCS3 remains implementation evidence only. Single-player and TES3MP retain
separate physical start-to-visible-world gates over their shared engine path.

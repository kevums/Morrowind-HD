# ADR 0186: Reject cull-disable-only cloud repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1007
- Production behavior changed: no

## Context

WP1006 proved that front-face inversion changes zero pixels when control and
variant reuse one cloud packet and one frozen frame. That left uncertainty over
whether RSX cull enable, rather than the selected front face, was blocking cloud
fragments.

## Decision

Reuse the bounded WP1006 full-display capture. Submit the unchanged pass 2 cloud
packet with its source CCW/back-cull state and capture the control. Disable only
RSX culling, submit the exact same packet again, and capture the variant. Keep
front winding, depth, shader, texture, geometry, matrices, blend, atmosphere,
target, and camera unchanged. Restore culling before returning.

## Result

The RPCS3 run reaches exterior grid `(16,4)` with 11 post-transition world
draws, no fatal line, and no Cell ENOMEM. Both 1280x720 captures succeed and the
formal verifier passes all 11 gates.

The back-culled and cull-disabled images are byte-identical: zero of 921,600
pixels change, both FNV-1a hashes are `247b14b0b1fade39`, and both SHA-256 hashes
are `07298ca10ca190f894cabfee9ccb0a1d60842263102b18031368759e486503f9`.
Disabling culling alone is therefore not a cloud framebuffer repair.

## Consequence

Do not adopt a sky-scoped cull disable. The next same-submit A/B must keep
culling disabled for both draws and toggle only depth testing. A nonzero result
would localize the failure to depth rejection; another zero result would move
the boundary to vertex/fragment execution, texture sampling, or blending.

RPCS3 remains implementation evidence only. WP1007 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.

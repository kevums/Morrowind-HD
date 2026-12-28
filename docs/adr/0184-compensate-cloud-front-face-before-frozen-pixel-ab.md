# ADR 0184: Compensate cloud front face before frozen pixel A/B

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1005
- Production behavior changed: no

## Context

WP1004 showed that the negative-Y RSX viewport turns all 21 clip-surviving
cloud triangles clockwise while the packet's counter-clockwise front winding is
forwarded unchanged. Back-face culling therefore eliminates every triangle.
The next question was whether compensating that winding restores real raster
candidates without regressing the ordinary route.

## Decision

Build one EBOOT and two owner-content stages. Both contain a release-disabled
front-face trace sentinel; only the compensated stage contains
`wp1005-cloud-front-face-compensation.enabled`. When both are present, invert
only a sky pass 2 packet's front winding before backend submission. Normalize
the manifests after removing that one variant sentinel and require all 385
remaining files plus the owner-content hash to match.

## Result

Both runs pass the cabin-to-exterior grid `(16,4)` route with 11 post-transition
world draws, no fatal line, and no Cell ENOMEM. The full Cell image retains all
640 imports, all 33 host tests pass, and the formal verifier passes 10/10 gates.

The control preserves CCW, back-culls all 21 visible alpha-bearing triangles,
and has zero raster candidates. The compensated variant applies CW to the same
112-triangle geometry and same 21 window-clockwise visible triangles. All 21
become front-facing, none is culled, and all 21 are alpha-bearing raster
candidates. This proves the WP1004 cull diagnosis and the candidate repair.

The frames differ at 911495 pixels, but their dynamic sky inputs are not equal:
atmosphere emission, cloud alpha distribution, and transformed UV phase all
changed between launches. That framebuffer delta is therefore recorded but not
attributed to the compensation.

## Consequence

Front-face compensation causally restores cloud raster candidates, but correct
cloud pixels remain open. WP1006 must capture control and compensated readbacks
inside one frozen dynamic-sky state before deciding the production repair.

RPCS3 remains implementation evidence only. WP1005 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.

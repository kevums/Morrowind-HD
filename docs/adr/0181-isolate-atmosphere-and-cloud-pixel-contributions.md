# ADR 0181: Isolate atmosphere and cloud pixel contributions

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1002
- Production behavior changed: no

## Context

WP1001 proved that enabling the whole native sky route changes a stable set of
background pixels, but could not distinguish the atmosphere draw from the
cloud draw. Both packets return success from the RSX backend, and correct cloud
pixels remained an explicit open gate.

## Decision

Add one release-disabled sink sentinel,
`wp1002-suppress-clouds.enabled`, that omits only an already validated pass 2
draw before backend submission. It does not change extraction, shader mapping,
resource lowering, or the default path.

Build one EBOOT and stage three owner-content variants: full sky (passes 0 and
2), atmosphere only (pass 0), and no sky. Normalize their manifests after
removing the sky-route and cloud-filter sentinels, and require all 381 remaining
payload files plus the owner-content hash to match.

## Result

All 33 host tests pass and the full Cell image retains all 640 imports. Each
variant passes the ordinary cabin-to-exterior grid `(16,4)` route with 11 post-
transition world draws, no fatal line, and no Cell ENOMEM. Native traces contain
`[0,2]`, `[0]`, and `[]` respectively. The formal verifier passes 10/10 gates.

Atmosphere only changes 897862 frame pixels relative to no sky and produces
exactly 477615 blue background pixels where no sky is beige. Full sky and
atmosphere only have the same uniform 300x100 sky ROI. Across all 477615 exact
atmosphere-background pixels, adding the successfully submitted cloud draw
changes zero pixels.

Full sky and atmosphere only differ at 6906 non-background pixels: 6905 have a
maximum one-level channel difference and one has a larger delta. This pattern
does not establish a cloud image and is treated as run-to-run noise. No yellow
sliver pixel from the intermittent WP1001 control recurs in any WP1002 frame.

## Consequence

Pass 0 atmosphere has a proved background contribution in RPCS3. Pass 2 clouds
are submitted but have no observed background contribution in this captured
frame. WP1003 should capture the live cloud texture alpha distribution,
transformed clip/depth coverage, and sampled UV range before changing shader or
raster behavior.

RPCS3 remains implementation evidence only. WP1002 creates no hardware package
or request. Single-player and TES3MP keep separate physical start-to-visible-
world gates over their shared renderer infrastructure.

# ADR 0177: Classify all three sky bridge rejections

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-998
- Production behavior changed: no

## Context

WP997 corrected the timing-sensitive zero-sky census: three sky leaves enter the
same native root callback through child bin `-1`, but all three are rejected
before draw emission. The aggregate extraction statistics did not preserve the
ordered reasons.

## Decision

Retain the first eight ordered sky `RejectReason` values in `ExtractionStats`.
Behind release-disabled sentinel `wp998-sky-rejections.enabled`, write only
sky-containing invocations to a durable trace. Keep all bridge validation,
render state, content, camera, masks, callback topology, and collision behavior
unchanged.

## Result

RPCS3 completes the ordinary route in 353.426 seconds with 11 post-transition
world draws, 691186 nonblack world-region pixels, no fatal line, and no Cell
ENOMEM. Across all 2145 sky-containing invocations, the ordered triplet is
stable: `13,20,20`, or `MissingTexCoords`, `BlendingEnabled`,
`BlendingEnabled`. All three leaves are rejected and zero sky draws emit. The
formal verifier passes 13/13 gates.

## Consequence

One leaf first fails the geometry/texture-coordinate contract, while two leaves
require native blending support. Do not bypass those checks one at a time.
WP999 will capture a comprehensive resolved leaf contract—geometry arrays,
textures, program, modes, blend/depth functions, viewport/scissor, and
primitives—for all three leaves before any validation return, allowing the
smallest repair to be selected in one iteration.

RPCS3 remains implementation evidence only. WP998 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates; TES3MP additionally retains its session/network gate.

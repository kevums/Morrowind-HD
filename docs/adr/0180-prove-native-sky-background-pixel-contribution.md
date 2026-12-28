# ADR 0180: Prove native sky background pixel contribution

- Status: accepted RPCS3 implementation evidence
- Date: 2026-08-25
- Work package: WP-1001
- Production behavior changed: no

## Context

WP1000 proved that the exact live atmosphere and cloud packets return success
from the production RSX backend. A successful draw submission does not prove
that either draw changes the framebuffer, nor that any resulting sky pixels are
correct.

The WP967 release-disabled route sentinel already provides a fail-closed way to
suppress all sky leaves before resource lowering. It can therefore provide a
same-EBOOT comparison without adding renderer behavior.

## Decision

Stage a `sky-enabled` and `sky-suppressed` owner-content variant from the exact
WP1000 EBOOT. Require all 381 common payload files to be byte-identical; the
only staged difference is `USRDIR/openmw/wp967-route-sky.enabled`. Run the same
ordinary DualShock 3 cabin door route and capture the same post-transition
frame in each variant.

Compare a fixed background-only ROI and the complete 1280x720 readback. Require
the enabled variant to retain both successful native sky records and the
suppressed variant to emit none. Retain an anomalous control capture rather
than discarding it, then require a clean repeat to agree closely with the
independent WP1000 baseline.

## Result

Both variants pass the cabin-to-exterior grid `(16,4)` gate with 11 post-
transition world draws, no fatal line, and no Cell ENOMEM. The clean enabled
repeat records pass 0 and pass 2 native submissions; the suppressed twin has no
native sky trace.

The clean enabled frame changes 897861 of 921600 pixels relative to the
suppressed frame. Exactly 477615 background pixels change from beige
`(245,235,224)` to blue `(206,227,255)`. The fixed 300x100 sky ROI is uniformly
blue when enabled and uniformly beige when suppressed. The clean repeat differs
from the independent WP1000 enabled baseline at only 707 pixels.

The first enabled control also passed every runtime gate but contained 128
yellow pixels in intermittent horizontal slivers; 64 were inside the fixed
ROI. The clean repeat and the earlier WP1000 frame contain none in that ROI.
The source of that intermittent capture anomaly remains unresolved.

## Consequence

WP1001 proves that the native sky route has a reproducible visible background
contribution in RPCS3. It does not independently attribute pixels to pass 2
clouds, prove the intended weather appearance, resolve the intermittent
slivers, or certify the exterior image. WP1002 should split pass 0 atmosphere
from pass 2 clouds with paired same-build captures and use draw-local tracing
if the slivers recur.

RPCS3 remains implementation evidence only. WP1001 creates no hardware package
or request. Single-player and TES3MP keep separate physical start-to-visible-
world gates over their shared renderer infrastructure.

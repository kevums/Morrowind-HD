# ADR 0291: Rebalance far residency toward the camera

## Decision

Promote camera-aware far-reference selection and retention for the bounded PS3
exterior residency path. Keep every eligible reference within 2048 units ahead
of the far tier. Within the existing visible-scenery tier from 2048 to 4096
units, prefer references inside a 0.75-radian camera half-angle. When stationary
settling has reached its 160-resident target but camera-visible far references
are absent, retire up to eight far references outside a 1.0-radian retention
half-angle and use the existing activation loop to refill.

The 0.25-radian hysteresis avoids exchanging references at the same view
boundary. Distance retirement, the eight-reference update budget, the 8 MiB
pre-activation floor, the 3x3 terrain/cell ring, and all reference eligibility
classes remain unchanged.

## RPCS3 evidence

The matched camera and exact ESM-instance audits are:

- control: `reports/runtime/wp1125-base-morrowind-near-mixed-detail-priority-v1-rpcs3-0002`
- candidate: `reports/runtime/wp1127-base-morrowind-camera-visible-far-rebalance-v1-rpcs3-0001`
- control audit: `reports/renderer/wp1126-final-residency-audit.json`
- candidate audit: `reports/renderer/wp1127-camera-visible-far-residency-audit.json`

At the panorama-ready marker, WP1125 has 168 residents, two missing references
inside 2048 units, and 15 missing among 39 eligible far references in the
camera view. WP1127 has 189 residents, zero missing near references, and all 39
camera-visible far references resident. Exact event-to-ESM matching has no
failures and less than 0.01-unit maximum error.

Before capture, WP1127 performs 20 rebalances and retires 131 far references;
the minimum retirement distance is 2048.597 units, so near content is not
evicted. Every successful activation begins with at least 9,347,072 bytes
available. Capture occurs with 9,347,072 bytes available and no memory block.
The later route still respects the 8 MiB floor. RPCS3 reports no fatal, Cell
ENOMEM, or `std::bad_alloc` event and averages 40.56 simulated FPS.

The legacy runner reaches its durable panorama and canonical-route markers but
remains open-ended, so it is terminated at 900 seconds. This lifecycle is not
used as a peaceful-shutdown claim.

## Remaining visual gap

Completing capture-time residency does not remove the pale horizontal band.
The fixed 1280x720 comparison changes 402,469 pixels, but the classified pale
band contains 109,945 pixels versus 109,797 in WP1125. Visual inspection also
shows essentially the same broad pale region.

WP1127 therefore closes camera-relative scene residency, not broad visible-
world rendering. The next diagnostic must trace a directly-ahead owned object,
`flora_bc_tree_02` refnum 266883, from OpenMW scene insertion through native
geometry upload and RSX draw submission. Further residency expansion is not
justified until that boundary is measured.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove a complete
single-player world, TES3MP, or physical-PS3 behavior. No hardware package is
created or requested; both start-to-visible-world gates remain open.

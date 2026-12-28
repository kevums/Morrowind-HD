# ADR 0274: Reject early opaque atmosphere repair

## Decision

Do not accept the WP1110 packet-level two-sided opaque atmosphere repair. The
single-player route remains active, but its captured 1280x720 panorama becomes
near-black instead of restoring the missing exterior background.

The next candidate will reassert the atmosphere fragment program and required
raster state after texture binding, immediately before the final pass-0 draw.
This follows the ordering used by the successful WP1108 diagnostic atlas while
leaving cloud pass 2 and non-sky packets unchanged.

## Evidence

RPCS3 records exactly one WP1110 marker for a pass-0 packet lowered from back
culling with alpha blend to no culling with blending disabled. The route still
submits 469 world draws and 226 geometry uploads, returns to the world after
character creation, and reports no fatal or allocation failure.

The accepted panorama contains 921,496 exact black pixels out of 921,600. Its
remaining 104 pixels are the crosshair; it contains neither WP1108's sky blue
nor WP1109's blank background color. Applying the intended packet state before
the later texture/program setup is therefore insufficient and regresses the
composed image. The leading candidate is late RSX program/state ordering, not a
failure to load the exterior records or submit world geometry.

RPCS3 is implementation evidence only. No WP1110 hardware package is created
or requested. Foliage, broad-world correctness, and physical single-player
start-to-visible-world remain open. TES3MP-specific work remains deprioritized.

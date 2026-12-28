# ADR 0279: Reject visible water as the pale horizon owner

## Decision

Do not treat the remaining pale Seyda Neen horizon rectangle as a simple-water
shading defect. A dormant WP1115 switch replaces only the bounded simple-water
fragment program with opaque constant magenta while preserving its native eye
transform, geometry, depth test, and draw route. Keep the switch diagnostic
only and continue the repair at uncovered land/grid or clear/fog ownership.

The control and probe stages use the exact same EBOOT. The probe differs only
by `USRDIR/openmw/wp1115-water-coverage.enabled`; production behavior remains
unchanged when that sentinel is absent.

## Evidence

Both accepted RPCS3 runs load only `Morrowind.esm`, traverse the normal new-game
route, preserve the 20-resident/17-collision chargen boundary, settle to 128
exterior residents, and produce a fresh 1280x720 panorama. The control emits no
WP1115 record. The probe emits exactly one record for the 6,400-vertex,
9,600-index simple-water draw with depth testing enabled and depth writing
disabled. Both formal runner gates pass with no fatal line, Cell ENOMEM,
`std::bad_alloc`, or residency memory-floor block.

The control panorama contains 5,753 exact `(245,235,224)` pixels in one main
component at x=950..1055, y=316..377. The probe contains 5,715 at x=962..1067,
y=316..376; the small horizontal shift follows the slightly different camera
position. Neither panorama contains any exact or near `(255,0,255)` pixel.
Therefore the pale component persists without visible constant-magenta water
coverage and is not owned by visible simple water at this camera. It remains an
uncovered background/clear region whose land-grid and clear/fog ownership must
be classified next.

This is RPCS3 implementation evidence only. It does not establish behavior on
a physical PS3. Broad-world and single-player completion remain open, and no
WP1115 hardware package is created or requested.

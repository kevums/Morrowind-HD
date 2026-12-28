# ADR 0091: Exclude terrain lighting before the fragment/raster split

## Decision

Treat terrain lighting, fragment output, and visible raster coverage as three
separate renderer gates. WP1100 closes the terrain-lighting-input gate by
running two opt-in variants of the same executable: one uploads white global
ambient to every terrain draw, and the other uploads white material emission.
Neither diagnostic is a release default, and a stage containing both sentinels
is rejected.

Because both white inputs remain ineffective in the captured framebuffer, do
not continue changing OpenMW sunlight, material emission, vertex colors, or the
terrain vertex-lighting equation. The next emulator-only test binds the existing
input-free constant-magenta fragment program to opaque terrain base draws. A
visible magenta surface will isolate the production terrain texture/fragment
path; no magenta surface will move the fault to raster coverage, depth, culling,
placement, or final surface visibility.

## Evidence

Both accepted WP1100 RPCS3 runs use EBOOT SHA-256
`dffc38496dca0a34426fada52bc7f2f15b1471672d938500f1c49a67774ad2ff`,
load only `Morrowind.esm`, complete the scripted single-player route through
the Census Office class-choice state, submit 469 world draws and 210 geometry
uploads, and record no fatal, `std::bad_alloc`, or CELL ENOMEM event.

The ambient variant records upload `(1,1,1,1)` with source emission zero. The
emission variant records upload `(1,1,1,1)` with source ambient `(0.3,0.3,0.3,1)`.
Both WP1100 gates pass, yet visual inspection shows black LAND beneath and
beyond the dock. A fixed 180x120 black-ground region has limited-range luma
averages 17.5683 and 17.5427 respectively, with minimum luma 16 in both frames.

RPCS3 is implementation evidence, not physical-hardware proof. Kevin's physical
observation remains limited to cabin or wooden-door geometry. Ordinary
single-player start-to-visible-world is still open; TES3MP is separately open
and deprioritized. No WP1100 hardware package exists or is requested.

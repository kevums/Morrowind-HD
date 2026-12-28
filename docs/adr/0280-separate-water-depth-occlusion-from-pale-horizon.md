# ADR 0280: Separate water depth occlusion from the pale horizon

## Decision

Accept the native simple-water geometry, transform, clip, and raster path at
the current Seyda Neen panorama. Do not claim its production depth occlusion
is wrong: the camera faces inland and the water plane can legitimately remain
behind the dock and ground. Treat the pale horizon rectangle as a separate
missing-distant-scenery or background-coverage problem.

WP1116 uses one EBOOT for a production control and a diagnostic stage. The
diagnostic replaces only the water fragment with opaque magenta and disables
its depth test while retaining read-only depth and the source transform. The
switch is dormant in production.

## Evidence

Both RPCS3 runs load only `Morrowind.esm`, preserve the 20-resident and
17-collision chargen boundary, settle to 128 exterior residents, and pass the
formal class-choice gate without fatal, Cell ENOMEM, `std::bad_alloc`, or
memory-floor events. Average simulated rates are 36.74 and 38.15 FPS.

The control contains no magenta. With depth bypassed, the same water mesh
produces 236,612 exact magenta pixels from y=426 through the bottom of the
1280x720 panorama. This proves the water geometry and native transform reach
RSX and rasterize. The pale component remains 5,779 and 5,717 pixels around
y=316..377 in the two runs, entirely above the water coverage. Thus water
cannot own that pale horizon block.

The next bounded repair is memory-gated activation of visible scenery beyond
the current 2,048-unit object-residency radius. Neighbor LAND is already
resident; distant buildings, statics, doors, containers, lights, and actors
remain dormant and are the strongest remaining owner of the through-town gap.

This is RPCS3 implementation evidence only. It does not establish physical
PS3 behavior, correct water appearance from a water-facing camera, broad-world
completion, or single-player completion. No hardware package is created or
requested.

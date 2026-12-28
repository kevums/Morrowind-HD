# ADR 0288: Use the desktop reference to reject a grey-horizon regression

## Decision

Do not treat the weather-colored horizon backdrop as the remaining PS3 world
regression. A matched stock OpenMW 0.51.0 desktop capture shows the same broad
cloudy-day fog backdrop over water. Preserve OpenMW's clear/fog-color contract.

Treat the desktop comparison as evidence for two narrower gaps. The PS3 frame
has a flat atmosphere instead of the desktop cloud texture and fog gradient.
More importantly for world continuity, the current PS3 dynamic-residency queue
activates only references classified as `visibleScenery`; it never reaches
near mixed-detail references even when they are inside the ordinary 2,048-unit
radius. The next correction must prioritize every eligible near reference
before extended far scenery. It must not increase the LAND ring or memory
floor and must retain bounded retirement and activation budgets.

## Matched desktop capture

The existing WP110 cache contains the locked OpenMW 0.51.0 revision
`f4bec41444` Windows runtime and apitrace 14.0. WP1124 uses only
`Morrowind.esm` and `Morrowind.bsa`, a 1280x720 window, 2,048-unit view
distance, no distant terrain, no object paging, no shadows, and cloudy weather
in the Bitter Coast region. The fixture positions the player at
`(-9260.380859,-72831.789062,92.262573)` with the WP1121 marsh yaw converted
to `-166.747` degrees and hides the GUI.

The accepted local trace is
`F:/DEV/OpenMW PS3/.cache/wp1124-desktop-marsh-reference-0005/marsh_reference.trace`.
It contains 8,817 replayable frames and has SHA-256
`ac2f8b88db2ff4db6abec7baadf2a244855fa09a45e0bd9bc79b089fb387cc21`.
The settled 1280x720 snapshot at swap call 13,945,360 has SHA-256
`1a0fc11a8df15481b30e28d4ea910950be5ab54bef0ad16c8b850b531262cca7`.
The normalized trace contains 542,137 draws, 23 shader sources, and 13 linked
program permutations.

## Image classification

The desktop frame contains 232,754 pale pixels and visibly uses the cloudy fog
backdrop over open water. Therefore, the existence of a pale middle horizon is
normal OpenMW behavior at this view. Its top-sky region contains 13,078 unique
colors with per-channel standard deviations of approximately 20.52, 14.59,
and 9.35 because cloud texture and fog gradients are present.

The accepted WP1121 PS3 frame contains the already classified 112,441 pale
pixels, but its corresponding top region has only two colors; 93.96% of that
region is one flat color. The PS3 frame still contains 396,363 dark-world
pixels and 225,158 in the bottom quarter, so near terrain and geometry are not
wholly blank. The desktop reference rejects the grey-horizon hypothesis while
preserving the independent incomplete-cloud and world-continuity gaps.

## Near-reference priority finding

Owned `Morrowind.esm` inspection identifies `flora_bc_fern_01` in exterior
cell `(-2,-10)` as a harvestable `CONT` reference using
`f/Flora_BC_Fern_01.NIF`. It is about 1,625.64 units from the captured player
and 39.59 degrees from the PS3 camera yaw, so it is inside the ordinary
2,048-unit mixed-detail radius and view cone. It is visibly present in the
desktop shoreline.

The accepted WP1121 TTY records 192 dynamic activations: 53 at or below 2,048
units and 139 beyond it. Every activation has `visible_scenery=1`; none admits
`flora_bc_fern_01` or any other non-`visibleScenery` reference. The source sorts
that flag ahead of distance and stops stationary settling at its resident
target. Far statics can therefore saturate the queue before near harvestable
flora, containers, and other mixed-detail objects. This is the next directly
testable world-continuity defect.

## Evidence boundary

The desktop capture is reference behavior, and the comparison to PS3 is RPCS3
implementation evidence. Neither establishes complete single-player behavior
or physical PS3 output. No hardware package is created and no hardware test is
requested. The single-player start-to-visible-world gate remains open.
TES3MP-specific work remains parked and its independent gate remains open.

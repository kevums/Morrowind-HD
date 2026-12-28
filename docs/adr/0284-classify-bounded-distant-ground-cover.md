# ADR 0284: Classify bounded distant ground cover

## Decision

Accept WP1120 as evidence that a bounded distant ground-cover tier is safe to
resident, but do not promote it as a demonstrated visual repair. Preserve the
ordinary 2,048-unit mixed-detail radius. The diagnostic ground-cover mode may
also retain `ex_nord_rock_*`, `flora_bc_fern_*`, `flora_bc_grass_*`, and
`flora_bc_knee_*` statics to 4,096 units. The same-EBOOT control retains the
WP1119 structures, Bitter Coast trees, and terrain rocks without ground cover.

Explicitly exclude container mushrooms, the `bc mushroom 256` light,
furniture, clutter, and actors. Before expanding any more reference classes,
capture a wider unobstructed exterior route that can actually reveal whether
the missing layer changes the world image.

## Static classification

The WP1117 broad trace contained 25 distant ground-cover statics and one large
Nordic rock in addition to the bounded WP1119 classes. Direct inspection of
the owned `Morrowind.esm` established that the fern, grass, knee, and Nordic
rock records are `STAT`. The similarly named `flora_bc_mushroom_*` records are
containers, while `bc mushroom 256` is a light. Those non-static records are
not admitted by WP1120.

## RPCS3 evidence

The accepted-for-analysis same-EBOOT pair is:

- `reports/runtime/wp1120-base-morrowind-natural-control-v2-rpcs3-0002`
- `reports/runtime/wp1120-base-morrowind-ground-cover-tier-v2-rpcs3-0001`

Both runs use EBOOT SHA-256
`411404fdc4c94c02c5479f2e457eeb68648e7f24644aed0a41514392eda434c5`,
load `Morrowind.esm`, reach native world presentation and a 1280x720 panorama,
and report zero fatal, Cell ENOMEM, or `std::bad_alloc` events. The control
records 124 trace activations beyond 2,048 units, including 43 natural
landmarks and no ground cover. The refined run records 139, including 34
ground-cover activations and three large Nordic rocks, with no forbidden
distant class.

The minimum available memory readings are 15,114,240 bytes for the control
and 14,589,952 bytes for the refined run. Their average simulated frame rates
are 37.80 and 37.95 FPS. The small positive delta is treated as run variance,
not an optimization claim.

Both bridge panoramas contain the same substantial Seyda Neen buildings,
ground, bridge, doors, roofs, and actor. Ground cover is obstructed at this
viewpoint, so the image pair does not support attributing a visible improvement
to the policy. Residency and bounded cost are established; visual benefit is
not.

## Cold-compile classification and binary guard

The first control attempt spent its 600-second limit entirely in RPCS3 LLVM
compilation and never entered guest code. The exact retry used the completed
cache and reached the full route. This is a cold-compile timeout, not a game
grey-screen regression.

The final raw image SHA-256 is
`fabae1d0545aeb90c4e093c3961eef3399fe0d73c0519250893af5fb86e001db`.
It preserves the known-good PPC64 `.opd` size `0x280578` with zero unsafe
`retainNearPosition` compiler clones.

## Evidence boundary

This is RPCS3 implementation evidence only. Broad-world rendering, the full
single-player start-to-visible-world gate, and physical PS3 behavior remain
open. TES3MP-specific work remains parked and its separate gate remains open.
No WP1120 hardware package is created or requested.

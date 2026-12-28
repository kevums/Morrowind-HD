# ADR 0285: Use an open marsh view to separate land from distant scenery

## Decision

Accept WP1121 as the first unobstructed RPCS3 classification of the current
Seyda Neen exterior. Near terrain and ordinary world geometry are not wholly
blank. The south-facing view renders the shoreline, water, ship, dock posts,
and textured land. However, expected distant scenery remains sparse and a
large pale horizontal discontinuity occupies the middle distance.

Do not admit another broad reference class yet. Reuse this open marsh view to
separate two remaining defects: distant reference submission/visibility and
horizon, fog, or atmosphere continuity. The image proves that basic land
generation is not the sole cause, but it does not prove the pale band's root
cause.

## Same-EBOOT diagnostic design

Both runs use the same EBOOT SHA-256
`7a08b1e3763895e4dbee5d757676178235e06f006a0d04f10717df40047ee325`
and the same WP1120 ground-cover residency policy. The control retains the
existing town target `(-10453, -71858)`. One sentinel changes only the
ordinary controller-yaw target to the open southern marsh at
`(-10050, -75850)`.

The runtime logs the effective target independently of the inherited WP1092
baseline configuration marker. The accepted control reports yaw `-0.865105`;
the marsh run reports `-2.910292`. No direct camera write or teleport is used.

## RPCS3 evidence

The accepted-for-analysis pair is:

- `reports/runtime/wp1121-base-morrowind-town-view-control-v1-rpcs3-0002`
- `reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001`

Both load `Morrowind.esm`, traverse the single-player cabin and chargen route,
reach native world presentation, and capture a 1280x720 panorama. Each reports
34 bounded ground-cover activations, zero forbidden distant activations, 196
maximum exterior residents, zero fatal, Cell ENOMEM, or `std::bad_alloc`
events, and more than 14 MiB minimum available memory. Average simulated frame
rates are 37.19 FPS for the town view and 39.86 FPS for the marsh view.

The marsh image contains 370,870 dark world pixels, including 219,386 in the
bottom quarter. This matches the visibly textured land, waterline, ship, and
dock geometry and rejects a wholly blank-land classification. It also contains
112,441 pale pixels spanning rows 312 through 425. That large continuous band,
together with the sparse distant objects in an unobstructed direction,
establishes that distant-world continuity remains incorrect. The counters are
classification aids tied to the captured image, not a claim that their color
thresholds identify the rendering subsystem responsible.

## Cold-compile classification and binary guard

The first town-control attempt exhausted its 600-second limit in RPCS3 LLVM
compilation before guest entry. The exact retry reached the full route; the
marsh run then reused the compiled cache. The timeout is compilation latency,
not a grey-screen game regression.

The raw image SHA-256 is
`b31f8c55f5d87d68625433b2c91ad74d1d9cfc06ef381189cf898bcf640483dc`.
It preserves the accepted PPC64 `.opd` size `0x280578` and has zero unsafe
`retainNearPosition` compiler clones.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not establish a complete
single-player world or physical PS3 behavior. The single-player
start-to-visible-world gate remains open until correct world continuity is
demonstrated. TES3MP-specific work remains parked and its separate gate remains
open. No WP1121 hardware package is created or requested.

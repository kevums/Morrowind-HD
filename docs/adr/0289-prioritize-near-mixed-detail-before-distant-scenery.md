# ADR 0289: Prioritize near mixed detail before distant scenery

## Decision

Promote WP1125's near-first activation order as the PS3 production baseline.
Every eligible reference inside the ordinary 2048-unit radius is sorted ahead
of extended far visible scenery. References remain distance-sorted inside each
tier. Keep the existing activation budget, 8 MiB pre-activation memory floor,
retirement policy, resident target, 3x3 terrain ring, and reference-class
eligibility.

This repairs the starvation identified by WP1124 without treating the normal
fog-colored water horizon as broken geometry. It does not complete broad-world
rendering: the PS3 cloud sky and additional mid/distant reference coverage
remain open.

## Cause and repair

The WP1121 marsh run dynamically activated 192 references: 53 within 2048
units and 139 beyond it. All 192 were classified as visible scenery. No
non-visible-scenery near reference was admitted, including the owned
`flora_bc_fern_01` harvestable container 1625.644388 units from the final
camera. Far scenery could therefore fill the bounded residency target before
near containers, activators, lights, and actors reached submission.

WP1125 adds one near/far tier bit to each activation candidate. Near candidates
sort first; eligible far candidates follow. The far eligibility policy is
unchanged, so the second tier still contains visible scenery only. No new
reference class, terrain cell, memory budget, or draw path is introduced.

## RPCS3 evidence

Accepted implementation evidence is:

- control: `reports/runtime/wp1121-base-morrowind-marsh-view-v1-rpcs3-0001`
- repaired: `reports/runtime/wp1125-base-morrowind-near-mixed-detail-priority-v1-rpcs3-0002`

Both use the same base-Morrowind route, south-facing marsh target, 1280x720
readback, bounded terrain/water implementation, and controller-driven camera.
The final camera positions differ by less than four world units and yaw by
less than 0.01 radians.

The repaired run records one exact WP1125 marker, 96 near activations, 82 far
activations, 59 non-visible-scenery near activations, and one activation of
`flora_bc_fern_01`. The control records 53 near, 139 far, zero non-visible near,
and zero matching fern activations. No fixed-position update admits a near
candidate after a far candidate. Eight global near-after-far records are
expected because the player later moves and changes which references are
inside 2048 units.

WP1125 reaches 186 exterior residents. Every successful activation begins with
at least 8,560,640 bytes available, and no fatal, Cell ENOMEM, or
`std::bad_alloc` event occurs. Average simulated rate is 40.76 FPS. The
panorama differs from WP1121 in 413,276 pixels, including 392,332 in the lower
half and 3,281 newly dark lower-half pixels. Visual inspection confirms added
near dock geometry, most prominently the rope spanning the foreground.

The legacy route remains open-ended after its durable panorama marker and the
runner terminates it at the configured timeout. The WP1125-local gate and
readback are complete before termination; peaceful shutdown is not required
for this bounded classification. The broader single-player completion gate
remains open.

## Binary and evidence boundary

The raw ELF SHA-256 is
`1596e7f58b0cf02f5ed90a3a5fd36a1c2f2da0957c07841a129f4f7d6687b4f1`.
The packaged EBOOT SHA-256 is
`3c58e2bfd3c01279b0523c53a9bfb1fe8e84ca3e4efc7584b64d6296be8313b3`.
It preserves PPC64 `.opd` size `0x280578` with zero unsafe compiler clones.

This is RPCS3 implementation evidence, not physical PS3 proof. It does not
establish a complete single-player world or TES3MP session. TES3MP-specific
work remains parked, both start-to-visible-world gates remain open, and no
WP1125 hardware package is created or requested.

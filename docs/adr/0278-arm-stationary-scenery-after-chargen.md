# ADR 0278: Arm stationary local scenery after chargen

## Decision

Let PS3 exterior-reference residency continue settling nearby scenery while
the player is stationary, but arm that behavior only after the first chargen
world resume. Require an eligible dormant reference within 2,048 units, stop
the stationary bypass at 96 residents, admit at most eight references per
update, and retain the existing 8 MiB free-memory floor.

The original one-reference update and 256-unit movement gate left nearby
buildings and foliage dormant whenever the player stopped. An initial WP1114
variant enabled the larger budget before chargen suspension and polluted that
boundary: 33 residents and 30 collision skeletons replaced the required 20
and 17. That variant is rejected evidence. The retained variant arms only on
resume and resets the arm when the scene is cleared.

## Evidence

Two RPCS3 runs preserve the exact suspended boundary of 20 residents and 17
collision skeletons, then resume at 20. At one unchanged player position each
run advances through 36, 44, 52, 60, 68, 76, 84, 92, and 96 residents. Later
route movement reaches 128. Both runs contain 16 residency updates, zero
memory-floor blocks, no Cell ENOMEM, no `std::bad_alloc`, and no fatal line.
The minimum recorded pre-activation availability is 13,672,448 bytes, above
the 8 MiB floor. Average simulated rates are 37.61 and 38.31 FPS.

The resulting panorama contains the bridge, multiple buildings, doors,
posts, vegetation, ground, and the player together. It still contains 5,726
and 5,717 exact off-white pixels plus blue openings through the scene. Those
surface/coverage gaps remain the next renderer problem; broad-world and
single-player completion are not established.

This is RPCS3 implementation evidence only. It does not establish behavior
on a physical PS3. No WP1114 hardware package is created or requested.

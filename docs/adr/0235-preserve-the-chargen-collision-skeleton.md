# ADR 0235: Preserve the chargen collision skeleton under bounded residency

- Status: accepted emulator implementation evidence
- Date: 2026-08-27
- Work packages: WP-1057 and WP-1058
- Product priority: base Morrowind single-player
- Production target behavior changed: PS3 initial exterior residency policy

## Context

WP1055 reached the vanilla race-selection dialog, but its 16-reference actor-
corridor policy omitted the dock end beneath the player. The player and guard
finished around Z -124, so the UI/script evidence did not prove walkable dock
continuity.

WP1057 restored radial ordering while retaining nearby actors and the
16-reference ceiling. In RPCS3 evidence `0031`, the player then remained at
Z 92.263, but `chargen dock guard` fell to Z -120.900. The guard's authored AI
route starts at the far end of the dock before the player approaches it, so
player-centric dynamic residency cannot activate those supports in time.

The exterior contains 52 candidate references. Loading all 52 had preserved
collision but consumed memory and reduced the instrumented simulation rate.
The boot-critical walking surface is much smaller than the complete decorative
set.

## Decision

Retain nearby actors first. Then retain the owned chargen collision skeleton:
the ship trapdoor, invisible chargen collision barriers, boat, plank, and all
center/end dock segments. Order that skeleton by distance to the paths from the
player to nearby actors, then use ordinary radial distance as the fallback.
Raise the initial ceiling from 16 to 20, still deferring 32 of the 52 candidate
references. Preserve the existing 8 MiB activation floor and dynamic residency
system.

Do not prioritize ropes, sound activators, or other decorative clutter merely
because they lie close to the actor corridor. The targeted base IDs affect the
canonical owned Morrowind starting scene; other exteriors continue to fall back
to the general radial policy.

Add an acceptance condition independent of the race UI: the player must finish
the route at or above Z 50. A race dialog below that threshold is rejected as a
collision failure.

## Evidence

RPCS3 evidence `wp1055-owned-goty-canonical-race-traversal-rpcs3-0032`
retains 17 collision-skeleton references, two actors, and one radial fallback.
It includes all three center dock meshes and both end dock meshes. The normal
controller route reaches the vanilla race dialog at Z 112.675, after eight live
guard states. The ordered route, current native-world presentation, owned GOTY,
collision-continuity, and race-selection gates pass. No `std::bad_alloc`,
`CELL_ENOMEM`, route failure, or fatal line occurs.

The instrumented RPCS3 simulation rate spans 20.172 to 60.001 FPS and averages
37.609. Six earlier correct-surface runs with all 52 initial references average
34.631, making this run's average 8.6% higher. This comparison supports the
optimization direction; it is not a physical-PS3 frame-rate measurement or a
display-FPS certification.

The rebuilt Cell image passes strip, `sprxlinker`, NPDRM SELF creation, and all
640 imports. Sixty-six focused tests and both overlay reverse checks pass.

## Consequence and boundary

RPCS3 now proves a controller-driven canonical single-player route from the
prison ship through a collision-supported dock to the race-selection UI while
retaining a bounded exterior set. It does not prove that a race was selected,
character creation completed, the full game works, or physical PS3 behavior.
No hardware package is created or requested.

The next explicit base-game gate is ordinary controller selection of a race and
continued canonical character creation. Further performance work must preserve
the new collision-height gate. TES3MP-specific implementation remains parked,
the live server is preserved, and CECHA/B remains deferred.

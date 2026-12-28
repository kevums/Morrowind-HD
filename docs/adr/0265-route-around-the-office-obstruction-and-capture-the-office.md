# ADR 0265: Route around the office obstruction and capture the office

## Context

WP-1088 eliminated the Census office allocation failure with a diagnostic
base-Morrowind registration profile, but its route stopped at x=79.529 and its
only framebuffer capture came from the much earlier native-world boundary.
Consequently, the office cell and actors were resident without proof that the
office was visibly rendered.

An aggregate-only ESM3 cell inspector showed the office entry, the class NPC,
and the furniture placements. The direct line crossed the occupied side of the
room. A controller-driven path around the north side could test ordinary
collision and movement without writing the player position or teleporting.

## Decision

Add two office waypoints at (-16, 32) and (160, 32), then resume the existing
approach to the class NPC. All movement continues through SDL controller axes
and the normal OpenMW movement path. Reuse the existing bounded RSX readback
allocation, but arm it two seconds after entering the office. Suppress the old
shipwreck-door input automation when the canonical class route is active; the
sentinel is present only to retain and trigger the readback buffer.

The accepted RPCS3 run reaches both waypoints in order. Normal NPC proximity
behavior opens the class-choice UI before the diagnostic sends its explicit
activation hold. The office-specific 1280x720 capture contains 886,680 nonblack
pixels, including 676,957 in the world region. Visual inspection shows the
office architecture, furniture and clutter, lighting, and Socucius Ergalla.
There are no `std::bad_alloc`, `CELL_ENOMEM`, or fatal events.

## Consequences

The base-Morrowind office visibility gate and route to class choice are closed
in RPCS3. This is not physical-PS3 proof and is not ordinary single-player
completion. The diagnostic still excludes resident Tribunal and Bloodmoon
records, class creation is not finished, and the exterior beyond the retained
chargen corridor is still known to omit buildings, land, and foliage. Exterior
population is the next environment boundary; expansion reintegration remains
required after the base route is stable. No hardware package is created or
requested.

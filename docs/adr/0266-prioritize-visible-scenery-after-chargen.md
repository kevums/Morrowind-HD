# ADR 0266: Prioritize visible scenery after chargen

## Context

WP-1089 visibly rendered the Census office and reached class choice, but the
exterior remained blank beyond the narrow chargen route. The canonical Seyda
Neen cell at grid (-2, -9) already contains LAND and 316 references, including
237 statics, houses, trees, rocks, doors, actors, and foliage. The immediate
problem was not missing content. Seventeen collision-skeleton references plus
the actors and customs door consumed nearly all of the 20-reference initial
resident cap. After the race-selection suspension, residency restored only one
reference per update, without favoring visible scenery over activators and
sound markers.

## Decision

Keep the collision-safe initial cap unchanged. Once chargen resumes, allow the
WP-1090 diagnostic profile to activate up to eight nearby references per
residency update while at least 8 MiB remains available. Prioritize actors,
statics, doors, containers, and lights ahead of invisible activators and sound
markers. Continue to use the existing 2048-unit radius and ordinary SDL
controller route. Arm the bounded RSX readback when the real customs door is
focused, wait for capture, then activate it through the normal controller
button path. Do not write the player position, teleport, invoke GUI callbacks,
or use the engine console.

The accepted RPCS3 run restores 56 visible references with no memory-blocked
activation, `std::bad_alloc`, `CELL_ENOMEM`, or fatal event. Resident count
advances from 20 through 28, 36, 44, 52, and 60. The captured 1280x720 frame
visibly contains the textured Census Office exterior: door, plaster and
masonry facade, roof beams, lantern, and correct tooltip.

## Consequences

The first exterior-building visibility gate is closed in RPCS3, and batched
visible-scenery residency is retained. This is not proof of the broad Seyda
Neen environment: the camera is too close to certify multiple buildings,
terrain, or foliage. Grid radius zero also remains a later multi-cell streaming
limit. The next diagnostic will use the same ordinary controller route but
pause farther from the office for a wide capture. Tribunal and Bloodmoon remain
present in owner storage but unregistered in this base-only diagnostic; their
reintegration remains open. No physical package or hardware test is requested.

# ADR 0264: Isolate expansion residency from the base office route

## Context

The full-GOTY WP-1086 route entered the Census office transition with only
4,628,480 bytes of system memory available. The three required office actors
then consumed nearly all allocator margin, and the office room geometry failed
with `std::bad_alloc`. The next experiment needed to distinguish a renderer or
route failure from content-record residency pressure without changing the
executable.

## Decision

Create an RPCS3-only diagnostic stage using the exact WP-1086 EBOOT. Change only
`openmw.cfg`: register `Morrowind.esm` and `Morrowind.bsa`, while leaving the
owned Tribunal and Bloodmoon files present but unregistered.

This raises available memory at store setup from 78,356,480 to 93,429,760
bytes. At the office transition it raises available memory from 4,628,480 to
20,094,976 bytes. The base-only route loads the office actors, avoids all
`std::bad_alloc` and `CELL_ENOMEM` events, and reaches the named Census office
cell. Because the executable is unchanged, this localizes the prior office
allocation failure to the memory pressure of the registered expansion records.

Keep the profile diagnostic-only. Expansion support remains a product
requirement and must be reintegrated after the base route is stable. The run's
readback was captured earlier in the native-world sequence and is almost black;
therefore it does not prove that the office was visibly rendered. Route around
the measured office obstruction and add an office-specific capture next.

## Consequences

This is a decisive memory-causality result, not a single-player completion
claim. Office visibility, class selection, the rest of character creation,
populated exterior streaming, save loading, ordinary gameplay, the final GOTY
memory budget, physical-PS3 single-player, and TES3MP start-to-visible-world
remain open. No hardware package is created or requested.

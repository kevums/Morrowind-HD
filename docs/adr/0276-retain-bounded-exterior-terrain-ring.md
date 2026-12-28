# ADR 0276: Retain a bounded exterior terrain ring

## Decision

Retain the WP1112 PS3 exterior grid radius of one. Load LAND for the player
cell and its eight immediate neighbors, but initially retain object references
only in the player cell. Register neighbor references as dormant so the
existing 2,048-unit, eight-per-update, memory-gated activation policy can
promote only nearby scenery.

Reject the hypothesis that missing adjacent LAND caused the remaining
off-white opening in the Seyda Neen panorama. Move the next renderer gate to
the native water-surface path.

## Evidence

Two RPCS3 runs register the exact 3x3 cell set around cell `(-2,-9)`. The
player cell retains 20 initial references and all eight neighbors retain zero.
Both runs submit 31 terrain meshes at the census snapshot and observe 32
unique lighted terrain draws over time, compared with 16 in the radius-zero
baseline. Neither run records a fatal error, `std::bad_alloc`, or Cell ENOMEM.

The repaired atmosphere, Census office, dock, terrain, NPC, and crosshair
remain visible. The off-white opening also repeats: 5,678 pixels in the
accepted run and 5,819 in the repeat, with nearly identical screen-space
bounds. Loading adjacent LAND therefore did not fill it. Source inspection
shows the OpenMW water grid still crosses several unsupported native-bridge
contracts, making water the next independently testable candidate.

This is RPCS3 implementation evidence only. It does not prove broad-world
completion, foliage, clean session exit, or behavior on a physical PS3. No
WP1112 hardware package is created or requested.

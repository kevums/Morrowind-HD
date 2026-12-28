# ADR 0218: Localize the exterior actor failure to insertNPC

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1039
- Production target behavior changed: no

## Context

WP1038 proved that the settled exterior TES3MP remote actor throws in the first,
broad rendering-oriented `addObject` overload, before the later
physics/navigation and scale calls. That overload still included model lookup,
rendering insertion, node rotation, mechanics and ripple registration,
particles, physics-object insertion, and Lua notification.

WP1039 retained the WP1038 outer trace and added a player-only substage trace.
The accepted run completed the duplicate guard, corrected-model lookup, and
direct-node rotation boundaries. It then emitted
`exception:rendering_insertion` with `std::bad_alloc`; no node-rotation or later
substage began. Available memory repeated the WP1038 boundary exactly:
4,300,800 bytes before the call and 3,514,368 bytes at the exception.

The remote actor is constructed with the name-based `MWWorld::ManualRef`
constructor. That constructor calls `CellRef::blank`, whose default `RefNum`
has content-file index `-1`. Therefore the paged-node branch is not eligible:
the failing call is `Npc::insertObjectRendering`. That function directly calls
`Objects::insertNPC`.

## Decision

Classify the current exterior remote-actor failure as a `std::bad_alloc` in the
`Npc::insertObjectRendering -> Objects::insertNPC` call chain.

Do not yet classify `NpcAnimation` construction as the exact throw. The
`Objects::insertNPC` body first runs `insertBegin`, sets the actor mask, then
constructs the animation, inserts it into the object map, and attaches
inventory/container listeners.

WP1040 will trace those ordered substages. No memory or rendering policy will
change before the exact `Objects::insertNPC` substage is proven.

## Consequence

Model lookup, initial rotation calculation, paged-reference handling, and every
post-rendering-insertion operation are excluded from the immediate failure.
The next diagnostic can focus only on `Objects::insertNPC`.

No hardware package or test is requested. This is RPCS3 implementation
evidence and does not close sustained TES3MP or either physical visible-world
gate.

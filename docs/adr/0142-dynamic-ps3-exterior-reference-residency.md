# ADR 0142: Make PS3 exterior reference residency dynamic

## Status

Accepted for WP963 as RPCS3 implementation evidence on 2026-08-24. This is not physical-PS3 proof or unrestricted exterior-streaming certification.

## Context

WP962 proved ordinary controller travel from the shipwreck cabin through Azura's Coast cell `(16,4)` into adjacent cell `(16,5)`, but its 2,048-unit reference bound applied only when a cell was inserted. References outside that radius stayed absent even when the player approached them, so the diagnostic could not be retained as the PS3 runtime policy.

The PS3 memory boundary still requires a one-cell exterior window, 128 KiB heap-growth regions over 64 KiB physical pages, and explicit resource drains at cell transitions. Eagerly inserting all 162 destination references exhausted memory; simply removing the WP962 bound would restore that failure.

## Decision

On PSL1GHT exterior cells only:

- Register every eligible cell reference while initially inserting only references within 2,048 units of the actual player position.
- Re-evaluate residency after either 256 units of two-dimensional movement or 0.25 seconds, whichever movement-gated update occurs later.
- Retire resident references beyond 2,560 units and release their normal OpenMW rendering, physics, mechanics, Lua, navigation, and water-ripple state.
- After a retirement batch, clear native world resources, flush the normal unref worker, clear the OpenMW resource cache, and trim the allocator.
- Activate the nearest eligible dormant reference within 2,048 units through the normal `addObjectToScene` path, at most one per update and only while at least 2 MiB of system memory is available.
- Remove a cell's residency records when that cell unloads. Keep desktop exterior loading and residency unchanged.

The 512-unit hysteresis band prevents rapid activation/retirement churn near the view boundary. The memory floor and one-reference activation budget bound each update without changing simulation state or using a position write, teleport, or console command.

## Accepted evidence

The accepted RPCS3 run followed the ordinary SDL/OpenMW controller route: cabin door activation, cell `(16,4)` to `(16,5)` boundary travel, then another 3,506.523 units within `(16,5)`. Across that continuous route the dynamic policy activated 14 references and retired 21; specifically, the source phase retired 21 and the destination phase activated 10. Twenty-one residency summaries reported no memory block. The source unloaded once, the destination loaded once, and no `ENOMEM`, `std::bad_alloc`, or fatal diagnostic occurred.

After the movement completed, RSX captured a distinct 1280×720 framebuffer with 672,909 nonblack world-region pixels and SHA-256 `732834ecb08f4b0fae77016629c905b024c761fb9052dcdaadc9b6606609771f`. A later presentation still contained seven frame-world draws. Evidence is `reports/runtime/wp963-owned-dynamic-residency-rpcs3-0001`.

## Evidence boundary

RPCS3 is implementation evidence only. WP963 does not prove sustained roaming, reverse traversal into a previously visited cell, quest progression, or physical behavior. The single-player and TES3MP physical start-to-visible-world gates remain separate and open; they share the OpenMW engine, RSX, input, display, and content implementation, while TES3MP adds its session/network layer.

WP955 v1.84 remains the only pending physical package. No WP963 hardware package was created or requested, and no CECHA/B work was started.

## Consequences

WP962's initial-only bound is now a first-class moving residency policy on PS3 rather than a diagnostic dead end. The next independently testable gap is controller-driven return traversal from `(16,5)` to `(16,4)`, verifying that a revisited cell reconstructs nearby references and continues rendering without allocation failures.

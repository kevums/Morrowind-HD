# ADR 0143: Prove controller return through a revisited PS3 exterior cell

## Status

Accepted for WP964 as RPCS3 implementation evidence on 2026-08-24. This is not physical-PS3 proof, complete exterior-rendering certification, or sustained-roaming certification.

## Context

WP963 made PS3 exterior reference residency follow normal player movement, but its accepted route only moved outward from Azura's Coast cell `(16,4)` into `(16,5)`. It did not prove that unloading a cell discarded its residency records cleanly or that normal reverse travel could reload and repopulate the previously visited cell without allocator failure. Early WP964 emulator iterations also exposed two readback-timing traps: an immediate capture was black apart from UI, and a capture after one world draw was a flat bright frame.

## Decision

Keep the WP963 dynamic-residency policy unchanged. Add an opt-in RPCS3 diagnostic that becomes eligible only after WP963 completes, reverses the exact SDL left-stick axes through OpenMW's normal movement actions, crosses from `(16,5)` back to `(16,4)`, then continues at least 512 units into the revisited cell before settling. It must not write player position, teleport, or use the engine console.

Require the lifecycle to show `(16,4)` loaded twice and unloaded once, `(16,5)` loaded and unloaded once, and fresh residency registration for the revisited source cell. Require both activation and retirement activity, no memory block, no `ENOMEM`, no `std::bad_alloc`, and no fatal diagnostic.

Capture the WP964-specific framebuffer only after the current game frame has submitted at least 20 world draws. Reject black or nearly uniform bright captures independently of the inherited native-world readback gate.

## Accepted evidence

The accepted RPCS3 run traversed the full ordinary-controller route from the shipwreck cabin to `(16,4)`, onward to `(16,5)`, and back to `(16,4)`. The return leg displaced 4,085.820 units and settled 514.066 units beyond the crossed boundary. It recorded four activations, fourteen retirements, twelve residency summaries, and fifteen freed mapper objects without a memory block or allocation failure. The revisited cell registered four resident and 113 dormant references.

The WP964 readback was captured after 31 world draws. It is a distinct 1280×720 image with 691,088 nonblack world-region pixels and SHA-256 `9f51c6d0a89e42b56e9379218f3dca7d11fc6d73d2db597e7b21085ebab7e76f`. Visual inspection confirms textured actor geometry and HUD rather than a black or flat frame. The exterior background remains largely overbright or absent, so this evidence does not certify correct exterior scenery. A later presentation at frame 3,480 contained 29 world draws. Evidence is `reports/runtime/wp964-owned-return-traversal-rpcs3-0004`.

## Evidence boundary

RPCS3 is implementation evidence only. WP964 proves the controller-driven return, cell reload/unload lifecycle, dynamic-residency reconstruction, and post-return visible geometry in the emulator. It does not prove correct exterior rendering, sustained multi-cell roaming, quests, performance, or physical behavior.

The single-player and TES3MP physical start-to-visible-world gates remain separate and open. They share the OpenMW engine, RSX, input, display, and content implementation; TES3MP adds its session/network layer. WP955 v1.84 remains the only pending physical package. No WP964 hardware package was created or requested, and no CECHA/B work was started.

## Consequences

The first independently testable shared-infrastructure gap is sustained controller-driven roaming over several exterior cell transitions. That work must retain exact lifecycle accounting and include later varied, visible readbacks; it must not turn this emulator result into a physical or fully correct rendering claim.

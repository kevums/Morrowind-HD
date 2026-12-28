# ADR 0141: Bound PS3 exterior reference insertion before dynamic residency

## Status

Accepted for WP962 as an RPCS3 causal diagnostic on 2026-08-24. This is not a physical-hardware result and is not the final exterior residency policy.

## Context

WP961 proved that a normal controller A activation opens the real cabin door and reaches Azura's Coast exterior cell `(16,4)`. The next ordinary route drives OpenMW left-stick actions north into adjacent cell `(16,5)` without a direct position write, teleport, or console command.

The stock eager cell insertion path materializes all 162 references in `(16,5)` even though only 27 lie inside the configured 2,048-unit view radius at the crossing point. WP962's per-reference telemetry localized the failure after 71 completed rendering insertions: `ex_ashl_tent_04` then requested memory with only 40,960 bytes available, followed by `flora_emp_parasol_03`. The objects were more than 4,500 units from the crossing point. Repeated 917,504-byte shared-memory requests failed and the cell never completed, although the engine remained alive.

Smaller heap growth regions alone did not solve the peak. A 128 KiB region size avoids the prior mapper-object ceiling, while clean-boundary native-resource, terrain-view, unref-worker, resource-cache, music, readback, and allocator drains recover transient allocations. The remaining failure was eager insertion of out-of-view references.

## Decision

For the WP962 diagnostic image only:

- Keep the ordinary PS3 one-cell exterior window and zero loading threshold.
- Use 128 KiB heap growth regions over 64 KiB physical pages, with a 2,048-object ceiling.
- Sort exterior references by two-dimensional distance from the actual player position passed to `loadCell`.
- Insert references within 2,048 units and defer the rest for this initial-load diagnostic.
- Preserve unmodified desktop behavior.
- Continue to require the ordinary SDL controller route, old-cell unload, adjacent destination load, owner-linked content, unique post-stream framebuffer, later world presentation, and zero allocator/fatal failures.

The accepted RPCS3 run retained 23 of 114 references in source cell `(16,4)`, then retained 27 of 162 and deferred 135 in destination cell `(16,5)`. It crossed the boundary through normal controller movement, produced a verified 1280×720 framebuffer with 691,198 nonblack world-region pixels, and continued presenting with 25 frame-world draws. No `ENOMEM`, `std::bad_alloc`, fatal, position-write, teleport, or console evidence occurred.

## Evidence boundary

RPCS3 is implementation evidence, not physical PS3 proof. WP962 does not establish unrestricted exterior streaming because deferred references do not yet activate as the player approaches them. WP963 must replace the diagnostic initial bound with dynamic activation and hysteretic retirement, and must prove both directions of residency change under movement.

The single-player and TES3MP physical start-to-visible-world gates remain separately open. They share this engine, RSX, input, display, and content infrastructure; TES3MP adds its session/network layer. WP955 v1.84 remains the only pending physical package. No WP962 package was created or requested, and no CECHA/B work was started.

## Consequences

The emulator-visible allocator failure is causally isolated: loading all out-of-view references, rather than the adjacent-cell transition itself, consumed the remaining memory. The port now has a reproducible crossing baseline for designing dynamic residency. This checkpoint must not be promoted as a production streaming solution or sent for hardware certification.

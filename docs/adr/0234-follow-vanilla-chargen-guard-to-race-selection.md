# ADR 0234: Follow the vanilla chargen guard to race selection

- Status: accepted emulator implementation evidence
- Date: 2026-08-27
- Work packages: WP-1055 and WP-1056
- Product priority: base Morrowind single-player
- Production target behavior changed: PS3 memory/performance policy; controller route remains RPCS3 diagnostic-only

## Context

WP1054 proved canonical New Game, the Imperial Prison Ship, a real PS3 OSK
lifecycle, a committed name, and character-creation stage 1. The next ordinary
single-player boundary requires walking through the authored ship path,
activating `chargen_shipdoor`, crossing the Seyda Neen dock, and allowing the
vanilla race-selection event to run.

Early WP1055 iterations reached the exterior but steered toward a fixed dock
coordinate. Some runs happened to open the race dialog, while later runs
stopped or rotated at the endpoint. The fixed coordinate was not the authority.
The owned `Morrowind.esm` source for `CharGenRaceNPC` shows that
`chargen dock guard` travels toward `-8914, -73093, 126`, disables player
controls when the player is within 108 units, speaks, and then calls
`EnableRaceMenu` after `SayDone`.

The same combined run also exposed PS3 memory pressure and low simulation rate.
Repeated sentinel filesystem probes, retained OSK memory, optional sun queries,
eager audio loads, broad exterior residency, and the 512-square race preview
all competed for the constrained Cell address space.

## Decision

Use the fixed WP1055 sentinel only in RPCS3 diagnostics. Commit the name, follow
the authored interior pathgrid with SDL controller axes, aim at and activate
the real hatch with controller A, then acquire and follow the live
`chargen dock guard`. Refresh its target at most twice per second. Reset both
camera axes after hatch aiming. Treat the vanilla control-disable event as the
expected predecessor to the race menu; do not require a diagnostic endpoint
hold that the script correctly preempts.

For PS3 runtime pressure, cache immutable startup sentinels, release the OSK
container after use, retain the sun disc while bypassing legacy sun query/flash/
glare paths, defer optional music and spatial sound below an 8 MiB floor, bound
initial exterior residency to 16 actor/corridor-prioritized references, reduce
the race preview to 256 square, suspend non-actor world residents during
chargen, and keep the selection UI functional without its optional 3D head when
less than 6 MiB is available.

## Evidence

RPCS3 evidence `wp1055-owned-goty-canonical-race-traversal-rpcs3-0030`
performs normal single-player New Game, commits the name, traverses all 13
interior waypoints, activates the real hatch, acquires the live dock guard,
records 11 exterior guard states, observes the vanilla player-control disable,
and reaches the race dialog. The current native-world, owned GOTY, presentation,
and route gates all pass. It records no route failure, `std::bad_alloc`,
`CELL_ENOMEM`, or fatal line.

Across the instrumented route, simulation rate is 18.71 to 60.017 FPS with a
39.096 average; exterior steady states reach approximately 60 FPS. The low-
memory race preview defers the optional model before allocation and keeps race
selection controls enabled. The full Cell image passes strip, `sprxlinker`,
NPDRM SELF creation, and all 640 imports. Fifty-seven focused tests pass.

## Consequence and boundary

RPCS3 now proves the ordinary controller-driven single-player transition from
the prison-ship name stage to the vanilla race-selection UI. It does not prove
that a race was selected, character creation completed, or physical PS3
single-player works. No hardware package is created or requested.

The accepted route and guard end below the intended dock surface (approximately
Z -124 and -129). Therefore this checkpoint does not certify walkable dock
geometry or collision continuity. The next base-game gate is to retain the
collision-critical ship/dock references without surrendering the bounded
performance gain, then continue through race selection and the remainder of
character creation. TES3MP-specific implementation stays parked, and CECHA/B
remains deferred.

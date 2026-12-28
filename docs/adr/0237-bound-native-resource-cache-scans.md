# ADR 0237: Bound native resource-cache scans

- Status: accepted emulator implementation evidence
- Date: 2026-08-27
- Work package: WP-1060
- Product priority: base Morrowind single-player
- Production target behavior changed: renderer CPU efficiency only

## Context

The native OSG resource sink retains capacity for 4,096 geometry resources and
2,048 textures. A cache hit returned as soon as it found the matching resource,
but a miss continued through the complete capacity array even after finding the
first reusable empty entry. Cache clearing also visited both complete arrays.
The canonical prison-ship scene populated only 124 geometry entries and 59
texture entries during its first accepted extraction, so most of those checks
could not affect the result.

## Decision

Track the populated prefix of each fixed-capacity resource array. Search that
prefix for hits, invalidations, and reusable holes; append one slot only when no
hole exists. Clear and reset only the populated prefixes. Keep the original
capacities, byte budgets, backend handles, invalidation rules, hole reuse,
cache-full result, draw packets, geometry, and textures unchanged.

Expose cumulative slots inspected and maximum populated spans in the existing
resource statistics. Emit one native-world cache line when the ordinary native
world becomes active so an emulator run can prove that the optimized path was
actually exercised.

## Evidence

The host renderer test compiles with warnings as errors and passes. It proves a
one-entry repeated draw inspects exactly one geometry and one texture slot,
while all prior upload, hit, invalidation, budget, and clear assertions remain
green. Eighty-seven focused Python tests pass. The full Cell executable links
with all 640 imports.

RPCS3 evidence
`reports/runtime/wp1060-owned-goty-bounded-resource-cache-rpcs3-0001`
passes the inherited owned-GOTY visible-world, native presentation/readback,
canonical controller route, collision, and Dark Elf race-commit gates. It
submits 469 world draws, preserves all 17 chargen collision-skeleton references,
ends at dock Z 113.043, and records no `CELL_ENOMEM`, `std::bad_alloc`, or fatal
line.

The first native-world extraction inspects 22,016 geometry slots and 9,979
texture slots. The prior algorithm's conservative miss-only floor is 507,904
and 120,832 respectively, so the accepted run avoids at least 596,741 slot
checks, or 94.91 percent of that combined floor. The prior algorithm also did
hit work that the floor intentionally omits.

Instrumented RPCS3 simulation FPS changes from 37.916 in WP1059 to 38.078 in
WP1060, a 0.43 percent directionally positive change. Route timing, cold PPU
compilation, host scheduling, and diagnostic logging make that small delta too
noisy to certify. The deterministic accepted performance result is the bounded
cache work, not the emulator FPS delta.

## Consequence and boundary

This optimization removes wasted PPU work without lowering graphics quality or
suppressing required content. It does not establish physical-PS3 frame rate,
and no hardware package or test request is created. The frozen WP955 v1.84
hardware target remains unchanged.

Base single-player character creation is still incomplete. The next authored
boundary remains the post-race guard/script sequence that leads to canonical
class choice; TES3MP-specific implementation stays parked.

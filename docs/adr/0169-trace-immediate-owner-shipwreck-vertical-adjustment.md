# ADR 0169: Trace immediate owner-shipwreck vertical adjustment

- Status: accepted RPCS3 observation-only diagnostic
- Date: 2026-08-25
- Work package: WP-990
- Production behavior changed: no

## Context

WP989 recovered the accepted exterior camera at the owner door's X/Y and yaw,
but 361.788 units below the destination Z. The existing trace was captured
after transition and could not distinguish a forced `adjustPosition` snap from
a later physics fall. A placement fix was therefore premature.

## Decision

Build one release-disabled Cell diagnostic behind
`wp990-vertical-placement-trace.enabled`. On the ordinary cabin-door route it
records the exact player position entering `World::adjustPosition`, terrain and
water, actor collision state, `traceDown`, a separate hit-identifying vertical
ray, the committed move, the owner shipwreck collision object and AABB, and a
bounded series of player, actor, and camera samples after rendering updates.

The owner destination enters forced adjustment unchanged at
`(132578.84375, 37549.3828125, 403.359528)`. Adjustment raises the trace start
to Z `423.359528`, traces down one cell, returns Z `-83.133606`, and commits
that value immediately. The destination loses `486.493134` vertical units
inside the forced adjustment call. The identifying ray hits the terrain
heightfield at Z `-107.746094`, collision group 8, with no reference pointer.

The shipwreck physics object and collision shape both exist before adjustment.
Their world AABB is
`[131614.612409, 36625.529450, -586.216263]` through
`[133167.640265, 39106.733120, 861.058518]`, and contains the door destination
on all axes. An AABB overlap does not prove that an actual collision triangle
lies under the destination.

Across 120 recorded samples spanning updates 1 through 512, the actor is
grounded in every sample. There is no later downward transition from the
already-adjusted value. The first camera Z is `41.571609`, reproducing WP989's
independently recovered `41.571606` and explaining that observation without a
renderer matrix correction.

## Evidence and boundary

The normal WP961 route passes in RPCS3 with destination grid `(16,4)`, 18
post-transition frame-world draws, no fatal line, no `std::bad_alloc`, and no
cell ENOMEM. The WP990 verifier passes all ten stage, route, trace, owner-door,
trace, move, collision, update, mirror, and failure gates. Its first evaluation
incorrectly compared the ESM yaw `5.982988834` directly with the equivalent
runtime-normalized `-0.300196469`; circular comparison corrects that verifier
bug without rerunning RPCS3.

WP990 proves an immediate forced adjustment, not why the actor sweep finds no
shipwreck support. Do not yet bypass adjustment or change collision/render
transforms. The next gate must intersect the exact owner `RootCollisionNode`
triangles at and around the door destination and reproduce the runtime AABB.

RPCS3 remains implementation evidence only. No hardware package or physical
test is created or requested. Single-player and TES3MP retain separate
physical start-to-visible-world gates over their shared engine, placement,
collision, RSX, input, display, and content infrastructure.

## Consequence

WP991 is a static owner-content and source-contract analysis. If the exact
collision topology contains no supporting triangle, then placement policy is
the leading repair boundary. If support exists but the runtime sweep misses
it, the next bounded diagnostic must isolate transform, collision filtering,
or actor-trace behavior before any production change.

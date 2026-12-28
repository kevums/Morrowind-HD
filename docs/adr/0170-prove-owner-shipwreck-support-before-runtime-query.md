# ADR 0170: Prove owner shipwreck support before changing placement

- Status: accepted static owner-content and source-contract analysis
- Date: 2026-08-25
- Work package: WP-991
- Production behavior changed: no

## Context

WP990 proved that the ordinary cabin-door destination reaches
`World::adjustPosition` unchanged at Z `403.359528`, then immediately snaps to
Z `-83.133606`. The shipwreck physics object exists and its AABB contains the
destination, but the identifying ray reports terrain at Z `-107.746094`. An
AABB alone could not distinguish absent support from a runtime query defect.

## Decision

Intersect the exact owner `RootCollisionNode` without changing runtime code.
The schema-2 owner export contains 22 collision shapes, 672 vertices, and 530
triangles. Every non-rendered export shape is collision geometry, and the NIF
contains a nonempty `RootCollisionNode` with no `NC` visual-only marker.

Reproduce Bullet's hierarchy rather than comparing only exact transformed
vertices. Bullet first encloses each rotated child triangle mesh, unions the
child bounds into the compound-local AABB, then encloses that cached AABB under
the shipwreck instance rotation. With the exact
`Rx(-x) * Ry(-y) * Rz(-z)` column factor and zero concave/compound margin, the
emulated world AABB differs from WP990 by at most `0.000027066` units. The
alternative `Rz(-z) * Ry(-y) * Rx(-x)` factor is rejected. This independently
validates the owner export, transform order, and runtime object's reported
bounds.

The exact destination ray crosses three collision triangles within WP990's
trace interval, all walkable under OpenMW's 46-degree slope rule. The highest
crossing is Z `319.013920`, on NIF block 211 triangle 14, with upward normal
`(-0.198659, 0.197559, 0.959950)`. A conservative oriented rectangle matching
the actor's horizontal half extents overlaps five triangles, four walkable,
with walkable support reaching Z `330.362415`.

Therefore owner topology, missing geometry, and instance-transform order do not
explain WP990's terrain-only result. Static source inspection expects this
`STAT` reference to request `CollisionType_World`; its normal RootCollisionNode
does not request a visual-only override; registration calls Bullet
synchronously; and `traceDown` filters for World and HeightMap. Those contracts
make a runtime collision-group, broadphase, or triangle-mesh narrowphase
mismatch the next boundary, but they do not identify which one.

## Evidence and boundary

The formal verifier passes all twelve hash, owner, export, source, AABB,
transform, round-trip, and classification gates. It reuses the accepted WP990
RPCS3 trace and performs no new emulator run. Owner game content remains local,
unembedded, and undistributable.

Do not bypass `adjustPosition`, move the destination, replace the shipwreck
collision mesh, or change renderer transforms yet. WP992 must directly log the
shipwreck broadphase proxy group/mask and run exact-target ray and actor-sweep
queries that can name the hit object and child triangle behavior.

RPCS3 is implementation evidence, not physical PS3 proof. WP991 creates no
hardware package or request. Single-player and TES3MP retain separate physical
start-to-visible-world gates over shared engine, placement, collision, RSX,
input, display, and content infrastructure.

## Consequence

The placement failure is now narrower than owner content or transform. A single
release-disabled RPCS3 diagnostic can distinguish filter/proxy state from
narrowphase behavior before any repair is selected.

# ADR 0171: Trace runtime shipwreck narrowphase before repair

- Status: accepted RPCS3 observation-only diagnostic
- Date: 2026-08-25
- Work package: WP-992
- Production behavior changed: no

## Context

WP991 reproduced the runtime shipwreck AABB from all 22 owner
`RootCollisionNode` shapes and found walkable triangles below both the exact
door destination and the conservative actor footprint. WP990 nevertheless
resolved `traceDown` to terrain. Static source inspection expected the object
to be registered synchronously as `CollisionType_World`, but it could not prove
the live proxy/filter state or isolate broadphase from target narrowphase.

## Decision

Add one release-disabled Cell diagnostic behind
`wp992-collision-query-trace.enabled`. On the exact ordinary cabin-door trace,
observe the loaded shipwreck collision object, shape, broadphase proxy, world
array membership, group/mask, compound child count, object transform, shape
AABB, and proxy AABB. Run five named rays and two actor-shape sweeps without
mutating production state, then record the unchanged `MovementSolver` result.

RPCS3 observes the target at collision-world index 3 of 24 with a live proxy,
group 1 (`World`), mask 28 (`Actor | HeightMap | Projectile`), a 22-child
compound shape, and identical shape/proxy AABBs. The AABB is bit-for-display
identical to WP990 and differs from WP991's emulation only by the already
accepted float precision. Proxy registration, collision filtering, and the
broadphase bounds therefore do not explain the miss.

The short ray spans Z 423.359528 through 250 and encloses WP991's highest exact
center support at Z 319.013920. Global World/HeightMap, global all-filter,
direct-target downward, and direct-target upward rays all miss. A full direct
actor-shape sweep also misses the shipwreck. The global full ray and actor
sweep still hit group-8 terrain, and `MovementSolver` reproduces Z -83.133606.
Running the direct ray in both directions rejects one-sided triangle winding as
a complete explanation. The direct target calls do not depend on broadphase or
world filter selection, so the remaining boundary is the loaded compound
child/triangle representation or Bullet triangle narrowphase.

No-hit point and normal slots in Bullet callbacks are unspecified; the raw
trace contains incidental finite values in those slots. The formal verifier
uses only `hit=0` and exposes point/normal as null for misses.

## Evidence and boundary

The ordinary WP961 route passes in RPCS3 at destination grid `(16,4)` with 18
post-transition world draws, 548393 nonblack pixels in the world region, no
fatal line, no `std::bad_alloc`, and no cell ENOMEM. The WP992 verifier passes
all 11 stage, route, generation, query-set, proxy, result, finite-value, input,
TTY-mirror, and failure gates. The diagnostic EBOOT passed the mandatory
`ppu-strip -> sprxlinker -> make_self_npdrm` pipeline with all 640 imports
nonzero.

Do not bypass placement, replace the mesh, alter collision masks, or change the
instance transform. WP993 must compare the live 22 child transforms/AABBs and
the candidate child triangle vertices against the exact owner export and the
WP991 static support model. Only that comparison can distinguish a loader
representation defect from a mistaken static triangle-space assumption or a
Bullet narrowphase limitation.

RPCS3 remains implementation evidence only. No WP992 hardware package or
physical test is created or requested. Single-player and TES3MP retain separate
physical start-to-visible-world gates over shared engine, collision, placement,
RSX, input, display, and content infrastructure; TES3MP additionally has its
session/network layer.

## Consequence

WP993 is another bounded observation-only runtime diagnostic. It should report
all child transforms and AABBs, identify which runtime child corresponds to
WP991 shape block 211, and enumerate the exact candidate triangle vertices in
compound-local and world space. A production repair remains unjustified until
that evidence is classified.

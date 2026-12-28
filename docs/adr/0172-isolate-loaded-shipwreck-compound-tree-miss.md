# ADR 0172: Isolate the loaded shipwreck compound-tree miss

- Status: accepted RPCS3 observation-only diagnostic
- Date: 2026-08-25
- Work package: WP-993
- Production behavior changed: no

## Context

WP992 found the live owner `ex_de_shipwreck` collision object, its World-group
proxy, exact expected AABB, and all 22 compound children. Direct downward and
upward rays and a direct actor sweep nevertheless missed the compound at the
door destination. WP991's support model was still static, so a loaded child
transform, triangle, or child-shape narrowphase defect remained possible.

## Decision

Add one release-disabled Cell diagnostic behind
`wp993-compound-child-trace.enabled`. At the exact ordinary cabin-door
destination, record every loaded child transform, AABB, type, scale, and
triangle count. Enumerate the five WP991-selected triangles in both compound
and world space, restrict a second enumeration to children whose AABBs overlap
the short ray, and ray-test each child directly in both directions. Do not
alter production collision or placement.

RPCS3 records 22 scaled triangle-mesh children, 530 total triangles, and the
expected owner block order and per-block counts. The selected runtime vertices
match the WP991 owner model within `3.04e-5` locally and `2.99e-5` in world
space. The WP993 short interval ends at Z 250.359528, so the two expected
in-range support triangles are `(211,14)` at Z 319.013918 and `(233,51)` at Z
289.412449. The additional WP991 full-trace triangle `(233,16)` intersects at Z
-180.569147 and is correctly outside this shorter interval.

Direct child rays hit both in-range triangles in both directions. The enclosing
compound rays in WP992 miss both directions, and the actor sweep also misses.
The compound reports a live dynamic AABB tree. This rejects owner data,
child-to-block mapping, transforms, triangle vertices, child BVHs, top-level
proxy/filter/AABB state, and winding as explanations. The remaining observed
fault boundary is Bullet's compound dynamic-tree traversal.

Static source inspection further establishes that Bullet 3.17 uses
`btCompoundShape::getDynamicAabbTree()` for both compound ray queries and
compound convex sweeps. A null tree selects the existing exhaustive per-child
fallback for each path. OpenMW duplicates NIF compound shapes for runtime
instances, so a repair must cover both loader construction and instance-copy
construction; changing only one site is insufficient.

## Evidence and boundary

The WP993 verifier passes all 12 gates over
`reports/runtime/wp993-compound-child-rpcs3-0001`. The ordinary WP961 door
route reaches grid `(16,4)`, records 18 post-transition world draws, and has no
fatal or cell ENOMEM line. The native image has 640 nonzero imports and passed
the Cell SELF pipeline.

WP993 is diagnosis, not a production repair. It does not prove correct exterior
rendering or physical PS3 behavior. No WP993 package or hardware request is
created. Single-player and TES3MP retain separate physical start-to-visible-
world gates over shared engine, collision, placement, RSX, input, display, and
content infrastructure; TES3MP additionally has its session/network layer.

## Consequence

WP994 will disable dynamic compound trees only for PS3 NIF collision compounds
at both construction sites, then A/B the same ordinary route and queries in
RPCS3. Acceptance requires a null runtime tree, compound-level ray and actor
sweep hits consistent with the proven children, and a corrected production
`MovementSolver` placement. Host/static checks must preserve non-PS3 behavior.

# ADR 0173: Disable PS3 NIF compound DBVT after runtime A/B

- Status: accepted production repair with RPCS3 implementation evidence
- Date: 2026-08-25
- Work package: WP-994
- Physical PS3 evidence: no

## Context

WP993 proved that the loaded owner shipwreck has all 22 expected collision
children and all 530 expected triangles. Its selected runtime vertices match
the owner model within `3.04e-5`, and direct child rays hit the expected support
triangles in both directions. WP992's enclosing compound rays and actor sweep
missed those same children while the compound reported a dynamic AABB tree.

Bullet 3.17 uses `btCompoundShape::getDynamicAabbTree()` to select children for
both compound ray tests and compound convex sweeps. When the tree is null, the
same routines already contain exhaustive per-child fallbacks. OpenMW creates a
NIF compound in `BulletNifLoader` and then duplicates it for each runtime
`BulletShapeInstance`, so changing only the loader would recreate the tree.

## Decision

Under `__PSL1GHT__` only, construct NIF collision and avoid-collision compounds
with `enableDynamicAabbTree=false` in the loader and in the runtime duplication
path. Retain `true` on every other platform. Do not patch Bullet, alter owner
meshes, transforms, object/proxy filters, object placement, actor shape, or the
`MovementSolver` algorithm.

Run one owner-only RPCS3 A/B with both prior observation sentinels enabled. The
same ordinary DualShock 3 activation route must reach exterior grid `(16,4)`.
Acceptance requires:

- the loaded compound tree changes from present to absent while its 22-child,
  530-triangle owner mapping and selected vertices remain unchanged;
- the four short/global/direct rays and full global ray hit `ex_de_shipwreck`;
- both direct and global actor sweeps hit `ex_de_shipwreck`; and
- production `MovementSolver` resolves onto shipwreck support rather than
  group-8 terrain.

## Result

The formal WP994 verifier passes all 13 gates. The tree changes from 1 to 0.
Downward compound queries hit block 211 support at Z 319.013918 and the upward
query hits block 233 support at Z 289.412449, exactly matching WP993's direct
child evidence. Direct and global actor sweeps both hit the shipwreck at Z
330.934229. `MovementSolver` changes from `[132578.84375, 37549.382812,
-83.133606]` to `[132578.84375, 37549.382812, 331.934204]` without a placement
algorithm change.

The ordinary transition completes in 363.481 seconds with 11 post-transition
world draws, 682197 nonblack world-region pixels, no fatal line, and no cell
ENOMEM. The supported-camera RPCS3 frame visibly contains shipwreck planks,
railings, deck structure, and nearby rock geometry. This observation does not
certify lighting, sky, terrain, object transforms, or physical presentation.

## Consequence

Adopt the PS3-only linear child fallback as the production collision repair.
Its cost is O(number of NIF compound children) for affected query selection;
the accepted route exercises a 22-child object without transition or allocation
failure. Representative gameplay performance remains open and must be measured
later.

Continue with a supported-camera exterior render/identity census before making
another visual repair. No WP994 hardware package or physical test is requested.
Single-player and TES3MP retain separate physical start-to-visible-world gates
over shared engine, collision, placement, RSX, input, display, and content;
TES3MP additionally retains its session/network gate.

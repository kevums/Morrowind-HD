# ADR 0037: Pinned Cell Bullet collision runtime

- Status: accepted
- Date: 2026-08-14
- Work package: WP-415

## Context

After ICU and FFmpeg passed, the real Cell OpenMW configure stopped at Bullet
2.86 or newer. OpenMW requires double precision because its world-coordinate
and collision integration is compiled against 64-bit `btScalar`. Its build
also narrows the link surface to `BulletCollision` and `LinearMath`, despite
the generic CMake `FindBullet` module requiring dynamics and soft-body paths.

OpenMW's bundled fallback already pins Bullet 3.17 by URL and SHA-512, enables
double precision, and enables Bullet 2 thread safety. Keeping that identity
avoids inventing a second engine/dependency combination. The Cell target has
two compatibility differences: newlib does not provide the legacy
`<memory.h>` alias, and Bullet's old build appends C++11 even though the PS3
runtime supplement and OpenMW target use C++20.

## Decision

Pin the exact Bullet 3.17 archive already selected by OpenMW. Build only the
static `BulletCollision` and `LinearMath` targets with:

- `BT_USE_DOUBLE_PRECISION` and `BT_THREADSAFE=1`;
- OpenMP, TBB, demos, examples, Bullet 3, networking, EGL, and installation
  targets disabled;
- `-O2`, function/data sections, and the Cell PPU flags; and
- a final `-std=gnu++20` override after Bullet's inherited C++11 flag.

Supply a PS3 compatibility `<memory.h>` that includes standard `<string.h>`;
do not modify Bullet source. Reuse the validated WP-395 pthread and gthread
runtime for the contract's four C++ workers.

The contract constructs a DBVT collision world with a quantized-BVH triangle
mesh, box, and Z-axis capsule. It requires exact, millionth-quantized results
for three ray tests, a penetrating sphere contact, a swept-sphere collision,
and a box AABB. Four workers each construct an independent world and repeat
the full query set 64 times. Version 317, 64-bit `btScalar`, thread-safe
compile mode, all 256 iterations, every join, zero API errors, and identical
host/PPU semantic hashes are mandatory.

Add a configure-only OpenMW overlay for the native-RSX audit. It accepts only
explicit, pinned Cell include, `BulletCollision`, and `LinearMath` paths,
labels them 3.17-float64, and retains OpenMW's own double-precision
try-compile. Desktop discovery remains unchanged.

## Consequences

The host and RPCS3 contracts both pass with semantic hash
`e0243f1ad22b6c7e`. Every query value matches exactly, four workers create and
join, and all 256 concurrent iterations complete. The PPU contract reports
702,731 text, 22,732 data, and 268,008 BSS bytes: 993,471 bytes total before
filesystem/package compression and excluding unreferenced archive members.

The real OpenMW Cell configure finds the pinned Bullet pair and reports
`Bullet uses double precision`. Its next failure is OpenSceneGraph 3.6.5
discovery, including OpenThreads and the animation, database, GUI-event,
effects, particle, text, utility, shadow, simulation, viewer, and core OSG
components.

This closes Bullet source, ABI mode, basic collision semantics, bounded linked
footprint, thread-runtime, and configure-discovery gates. It does not certify
OpenMW's complete physics system, all NIF collision shapes, actor stepping,
terrain streaming, gameplay correctness, lock contention, final engine
memory, or physical-console frame time. The full archives are much larger
than the linked contract, so later whole-engine link maps remain authoritative.

No physical PS3 run is required for this correctness gate. Hardware becomes
necessary when representative OpenMW collision workloads can be measured
inside the frame-time and memory budgets.

## Revisit trigger

Re-run WP-415 if Bullet, OpenMW's Bullet surface, compiler, C++ mode, thread
runtime, compatibility headers, precision mode, build flags, collision
contract, or configure overlay changes. Reopen the decision if representative
physics workloads exceed budget, a required shape/query is missing, or a
physical console disagrees with the certified RPCS3 semantics.

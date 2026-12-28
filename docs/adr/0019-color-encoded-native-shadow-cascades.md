# ADR 0019: Color-encoded native shadow cascades

- Status: accepted for the isolated producer boundary; integration conclusion superseded by ADR 0020
- Date: 2026-08-14
- Work package: WP-130J

## Context

Repeatability note: later v0.33 reruns showed that its successful live image
was a historical single execution, not a stable baseline. ADR 0020 supersedes
the integration conclusion with repeated WP-130K visibility evidence.

WP-130I proved that the native backend consumes three shadow handles, but its
interior capture contains no caster pass and the borrowed maps are blank. The
next step needs three truly separate producer targets, alpha-cutout casters,
and deterministic readback evidence without assuming that RSX fragment kill
prevents an earlier hardware depth write.

Patching per-draw shadow fragment constants was unstable in the pinned RPCS3
route. Fragment kill also did not reliably suppress the old depth write. A
bounded implementation should make rejected coverage explicit and keep the
runtime program ABI finite.

## Decision

Allocate three separate 256x256 render targets and encode normalized shadow
depth into each target's X8R8G8B8 color surface. Clear to white (`1.0`) and use
MIN blending for caster reduction. Disable hardware depth testing and writes
for the caster pass.

The `shadow_alpha` vertex program transforms position and UV, multiplies
material and vertex alpha, and exports normalized clip depth. Its fragment
program samples diffuse alpha and uses a fixed `0.5` cutoff. Surviving coverage
emits the encoded depth; rejected coverage emits `1.0`, which cannot change a
closer value under MIN blending. Register the completed color surfaces as the
three native shadow frame textures consumed by `world_lit`.

Keep the producer RPCS3 certificate separate from the WP-130I live Census
certificate until the same process can execute both repeatably. A one-off pass
is insufficient. The v0.35 producer build therefore omits the cache-only live
fixture and may not be cited as live outdoor shadow evidence.

## Consequences

The producer has deterministic evidence for distinct storage, three distinct
encoded depths, alpha holes, three accepted caster draws, and three native
frame-texture registrations. Color encoding uses four bytes per texel and the
current generic render-target allocator still reserves an unused paired depth
allocation, so later memory optimization can remove that allocation.

The cutoff is fixed at `0.5`; lowering and native submission fail closed for
any other threshold. Materials requiring another threshold need an explicit
finite shader permutation. The current native route also requires a diffuse
texture, so untextured casters need a bounded white fallback. Bias, cascade
selection, and comparison remain in the `world_lit` consumer. Outdoor caster
traversal and cascade matrix capture are not proved here.

The unresolved same-process black replay is a real integration defect. State
resets, synchronization barriers, backend reinitialization, warm-up draws, and
duplicate microcode storage did not fix it repeatably. The independent v0.33
live-world and v0.35 producer certificates remain valid, but they cannot be
combined into a handoff claim.

## Revisit trigger

Revisit this boundary when a real outdoor capture supplies `shadow_alpha`
packets and cascade matrices and the native process renders both their maps
and a non-black `world_lit` result repeatably. Revisit the fixed cutoff or
storage format only when captured material evidence or memory/performance
measurements require it.

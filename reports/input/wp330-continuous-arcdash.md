# WP-330 continuous collision-resolved ArcDash

Status: `portable_traversal_complete_openmw_adapter_pending`; evidence level:
`host_tested_and_ps3_compile_linked`.

## Outcome

Dual Move now has a bounded selected-location locomotion controller rather than
a teleport action. Its secondary hand renders a ballistic aim arc, and a
release commit is accepted only after walkable-surface, height, full-capsule
clearance, complete-navmesh-path, path-length, and capsule-sweep validation.

Commit starts a visible multi-frame traversal. Every frame emits only an
ordinary movement velocity, capped by speed and maximum frame time, after a
fresh capsule sweep and bounded collision sliding. The next real player centre
is fed back to the state machine. Dynamic blockage and lack of observed
progress cancel rather than tunneling or snapping to the target.

The controller is structurally dual-Move-only, has no conventional locomotion
axes, and fixes ArcDash aim to Move slot 1 / the hand opposite the dominant
attack hand. Device loss, menus, movement locks, cell/scene changes, invalid
world results, start drift, and timeout all fail closed. The player-visible,
no-blackout, and no-instant-relocation policy is explicit in every output.

## Verification

Release and ASan/UBSan suites pass 12/12. The new fake-world test performs a
complete trip over many frames, introduces a wall after commit, verifies the
capsule never crosses it, and observes the blocked cancellation. It also covers
all target/path rejection classes, wrong-hand input, deterministic output, and
large-frame step clamping.

Both native PPU targets compile and link with pinned PS3 GCC 13.2.0 under
warnings-as-errors. `ArcDash` uses fixed 64-point aim and 32-point navigation
buffers and performs no heap allocation.

## Evidence boundary

The portable controller and OpenMW-facing seam are complete. The concrete
Bullet/Detour adapter, actual movement-queue insertion, trigger interaction,
physical Move aiming, and simultaneous dual-Move/frame-packed performance are
not yet proven. `docs/wp330-openmw-arcdash-adapter.md` is the binding checklist.

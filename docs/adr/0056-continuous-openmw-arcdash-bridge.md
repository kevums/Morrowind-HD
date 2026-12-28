# ADR 0056: bridge continuous ArcDash into OpenMW movement

## Status

Accepted for WP-510.

## Context

WP-505 carried dual-Move ArcDash aim and commit intent through the native
sideband, but deliberately stopped before consuming it in OpenMW. Production
ArcDash needs the real player collision shape, Bullet collision queries,
Detour navigation, ordinary OpenMW movement, and a continuously visible
preview. It must never become a teleport, absolute-position write, fade, or
screen-blackout path.

The complete Cell executable is also at two independent size limits. The PPU
link has a nearly full 64 KiB TOC, while RPCS3's LLVM recompiler reserves a
fixed 2 GiB JIT region. Adding an otherwise small gameplay adapter can expose
either limit.

## Decision

- Consume ArcDash only for a ready `DualMove` profile whose configuration
  generation matches a fresh whole-frame sideband. Cancel when the sideband is
  stale for more than 100 ms, controls or movement are disabled, a GUI/menu is
  active, the player is dead, paralyzed, or knocked down, or the worldspace
  changes. Seamless exterior-grid changes in one worldspace remain valid.
- Derive the production capsule radius and half-height from
  `PhysicsSystem::getHalfExtents`. Use the real player shape for clearance,
  actor-shape sweeps, and collision contacts. Classify world, terrain, water,
  door, and actor hits without introducing a second collision model.
- Resolve navigation against the active OpenMW navigator with only walk and
  swim flags. Use fixed 32-entry polygon and straight-path buffers, reject a
  path that does not reach the destination polygon and
  `DT_STRAIGHTPATH_END`, and never use door-opening or pathgrid shortcuts.
- Run the adapter after mechanics and before OpenMW's ordinary physics update.
  Convert the controller's world velocity into player-local OpenMW units and
  call only `World::queueMovement`. Clamp requested vertical velocity to zero
  on dry land so OpenMW's normal actor solver owns steps, slopes, gravity, and
  contacts; retain vertical motion for swimming or flying.
- Render a continuously refreshed dotted ballistic arc and a valid landing
  cube through OpenMW's debug drawer. Keep the player visible and prohibit
  screen blackout and instant relocation in every controller phase.
- Emit compact `OPENMW_PS3_ARCDASH_START` and
  `OPENMW_PS3_ARCDASH_FRAME` telemetry. The frame schema carries generation,
  sideband sequence, phase/status/event/cancel, target/aim, Detour/path,
  request/queue/observed, collision, visibility, blackout, instant relocation,
  and constant-zero absolute-position/fade fields.
- Compile the three ArcDash translation units with size-oriented `-O2` choices
  that preserve the Cell ABI. Force the already-required asin/acos/atan/atan2
  libm objects to the first libm archive position so the established
  `--no-toc-sort` link remains inside the TOC window.

## Consequences

The complete GCC 13.2 PPU OpenMW target links the production Bullet, Detour,
preview, and ordinary-movement bridge. The final executable has 58,919,935
bytes of loadable text, 136 bytes below the v0.70 comparison ELF. Portable host
tests execute ArcDash policy/traversal behavior and OpenMW local-velocity/yaw
conversion; static and symbol gates prove the production bridge is present and
contains no teleport, absolute-position, or fade call.

RPCS3's LLVM decoder still exhausts its fixed JIT region while precompiling the
exact final SELF, even with four bounded compiler workers. Disabling LLVM
precompilation does not avoid RPCS3's mandatory module compilation. An isolated
static-PPU-interpreter run accepts the same SELF and reaches the repeatable
`_sysProcessElf` pre-main boundary with zero fatal lines and no global
configuration change. This certifies packaging and the emulator loader only;
it does not execute OpenMW `main` or observe live ArcDash.

Physical PS3 testing remains required for dual-Move aiming and commit, live
Bullet/Detour traversal, preview appearance, collision feel, controller
usability, and simultaneous dual-Move plus frame-packed 30 FPS performance.

# ADR 0138: Avoid speculative interior materialization on PS3

## Status

Accepted on 2026-08-24 for WP-959.

## Context

WP-958 established that the 163-reference `Mournhold, Royal Palace: Reception
Area` exceeded the then-current emulator-visible memory envelope. Per-reference
telemetry isolated two distinct costs. Effe-Tei's redundant beast animation
sources consumed 14,286,848 bytes, and after that cost was bounded all 163
references completed with 6,004,736 bytes free. OpenMW then loaded dozens of
connected interiors and failed at `Norenen-dur, The Teeth that Gnash`.

Caller telemetry resolved every connected-cell load to
`World::findInteriorPositionInWorldSpace`. `WindowManager::changeCell` uses this
breadth-first door-graph search only to place an interior on the global map. If
the search returns false, the existing caller uses the player's last known
exterior position. Actual door travel, active-cell loading, and the local map do
not depend on speculative graph materialization.

## Decision

On PS3, `findInteriorPositionInWorldSpace` may inspect an already-loaded cell,
but it must return the existing fallback before materializing an unloaded
connected interior. Record the available memory, the 24 MiB diagnostic reserve,
and the number of checked cells when that fallback is taken.

Also retain the independently safe memory policies established while isolating
the caller:

- clear departed-cell cached resource templates at the clean interior
  transition boundary;
- below a 24 MiB reserve, preserve a beast NPC's visible skeleton, body, and
  base animation while omitting redundant secondary default and Argonian-swim
  sources;
- resolve door-label destination metadata without loading destination
  references;
- suppress optional teleport-door destination prefetch below the reserve; and
- keep per-reference and caller telemetry compile-time opt-in and release-off.

The PS3 streaming global-reference behavior remains available, including a
bounded `getAll` path, but WP-959 did not exercise that `getAll` branch and does
not claim otherwise.

## Consequences

The exact owner-linked heavy Tribunal cell now completes all 163 rendering and
physics insertions in RPCS3 with no insertion exception, `std::bad_alloc`, or
`CELL_ENOMEM`. The global-map fallback occurs after one checked cell, no
connected interior is loaded before it, and the engine subsequently presents
725 world draws and an independently verified nonblack 1280x720 framebuffer.

RPCS3 is implementation evidence, not physical PS3 proof. This creates no
hardware package and requests no hardware test. WP-955 remains the pending
single-player physical start-to-visible-cabin gate. TES3MP's separate physical
start-to-visible-world gate also remains open; it adds its session/network layer
over the same shared engine, RSX, input, display, and content implementation.
No CECHA/B work is introduced.

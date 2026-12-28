# ADR 0027: Continuous collision-resolved ArcDash

- Status: accepted for OpenMW engine binding
- Date: 2026-08-14
- Work package: WP-330

## Context

Dual Move has no analog stick or directional pad available for ordinary
locomotion. Its selected-location mechanism must therefore be the profile's
only translation control, but the requested behavior is explicitly not an
instant teleport: the player must remain visible and move live to the selected
location, with collisions active and without a blackout.

Using OpenMW's teleport or absolute `moveObject` paths would bypass intermediate
collisions, cell movement, triggers, and visible traversal. A thin controller
ray alone is also insufficient because a ray can pass through an opening that
does not fit the player collision shape.

## Decision

Add a bounded, platform-neutral `ArcDashController` driven only by the existing
dual-Move `arcDashAim` and `arcDashCommit` intents. The aim source is fixed to
Move slot 1: the hand opposite the configured dominant/attack hand. A hand
mismatch is an invalid frame rather than a silent locomotion reassignment.

ArcDash has three phases:

1. While the secondary Move binding is held, sample a ballistic aim arc at 40
   ms intervals. The default launch speed is 7 m/s, gravity is 9.81 m/s², and
   aim range is capped at 8 m and 64 points.
2. Accept the first supported landing surface only after slope, rise/drop,
   player-capsule clearance, and full navmesh-path checks. Partial paths are
   rejected. The bounded path contains at most 32 capsule-centre positions,
   has a default 12 m length cap, and is capsule-swept before the target turns
   valid.
3. On release-to-commit, traverse that cached path at a default 5 m/s by
   emitting a world-space velocity every frame. Each step is capped to 50 ms,
   capsule-swept, given at most three collision-slide iterations, and reconciled
   against the next observed player centre. Deviation beyond the 0.75 m path
   corridor, lack of progress for 200 ms, dynamic blockage, timeout, device
   loss, menu entry, movement lock, or a true scene/cell transition cancels
   traversal.

The output contract contains only `requestedWorldVelocityMetresPerSecond` and
`queueOrdinaryMovement`. It contains no absolute-position command. The policy
is compile-time explicit: player visible, continuous motion, no instant
relocation, and no screen blackout.

`IArcDashWorld` is the engine seam. All portable coordinates use metres. Its
OpenMW implementation must:

- ignore the player in aim and clearance queries;
- classify world/terrain/water separately from doors and actors;
- use the player's full collision shape for clearance and sweeps;
- request a full `DetourNavigator::findPath` result using player agent bounds;
- convert navmesh ground points to capsule-centre points;
- convert the output velocity by `Constants::UnitsPerMeter` and into actor-local
  yaw space;
- queue it after ordinary character input and before the physics step, allowing
  OpenMW's existing movement solver to remain authoritative.

The bridge must never call `ActionTeleport`, Lua `teleport`, or an absolute
`World::moveObject` operation for ArcDash.

## Consequences

The fake-world suite performs a complete multi-frame trip and verifies more
than two visible movement frames, capped displacement, exact arrival, and the
absence of blackout/instant-relocation signals. It also covers wrong-hand
rejection, slope, clearance, unsupported actor landing, unavailable/no/partial
navigation, invalid/long/blocked paths, malformed world results, start drift,
large-frame clamping, deterministic output, device/menu/cell/movement
interruptions, and a dynamic wall introduced only after commit. The actor
never crosses that wall's capsule boundary and cancels after loss of progress.

Release and ASan/UBSan suites pass 12/12. The same source compiles and links in
both native PPU targets under pinned PS3 GCC 13.2.0 with warnings-as-errors.

This proves the portable target/traversal policy, not the OpenMW adapter, live
Bullet collision-shape queries, live Detour paths, trigger behavior during a
dash, physical pointing comfort, or the dual-Move plus frame-packed 30 fps
gate. Those claims remain open until the full engine layer is running.

## Revisit trigger

Bind `IArcDashWorld` as specified in the WP-330 adapter checklist, then capture
physical `OMI3` aim traces and runtime movement telemetry. Tune speed, range,
slope, and cancellation values only from that evidence. If live Bullet shows
the existing public sphere sweep cannot represent the actor shape safely, add
a narrow self-ignoring actor-shape sweep rather than substituting a sphere.

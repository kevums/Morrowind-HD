# WP-330 OpenMW ArcDash adapter checklist

This checklist binds the verified portable controller without changing its
no-teleport semantics.

## Frame order

1. Route dual-Move input and compose both tracked-hand rays.
2. Select `selectArcDashAimRay(configuration, presentation)`, which is always
   Move slot 1 / the hand opposite the dominant attack hand.
3. Read the player's actual Bullet collision centre and dimensions.
4. Run `ArcDashController::update` before physics simulation.
5. If `queueOrdinaryMovement` is true, convert metres/second to OpenMW units
   with `Constants::UnitsPerMeter`, rotate world velocity by inverse actor yaw,
   and call `World::queueMovement` after the ordinary character controller has
   queued its value. This intentional last write disables conventional dual-
   Move translation while retaining OpenMW's movement solver.
6. On the next frame, feed the newly simulated collision centre back into the
   controller. Never predict success from the prior requested velocity.

Do not call `World::moveObject`, `ActionTeleport`, a Lua teleport API, loading
fade, or screen blackout from this path.

## Physics mapping

`castAimSegment` maps to `PhysicsSystem::castRay` with the player ignored and a
mask containing world, height map, door, actor, and water. World/height-map
hits can be walkable; water uses the water policy; doors and actors are shown
as invalid targets.

The current public `PhysicsSystem::castSphere` does not prove full player-shape
clearance. Add a narrow self-ignoring query that sweeps the player's actual
Bullet convex collision shape and a zero-distance/contact variant for
`capsuleClear`. Use the same collision groups as actor movement. Keep this API
inside the physics adapter and do not expose Bullet types to `ArcDash.hpp`.

## Navigation mapping

Use `World::getPathfindingAgentBounds(player)` and
`DetourNavigator::findPath`. Permit the appropriate walk/swim flags for the
current medium; do not use partial success and do not plan through a closed
door. Convert OpenMW units to metres at the adapter boundary. Detour returns
surface positions, so lift each point to the actual collision-shape centre
before storing the bounded `ArcDashPath`. Reject overflow rather than
truncating a path.

`cellChanged` means an interior/exterior scene transition or other invalidated
world identity, not an ordinary seamless exterior-grid update.

## Runtime evidence required

- recorded aim arc, landing classification, and Detour status;
- number and timing of traversal frames;
- requested versus observed displacement each frame;
- collision fraction/normal and cancellation reason;
- proof that activation triggers encountered during live travel behave like
  ordinary movement;
- proof that no absolute-position or fade API ran;
- timing while dual Move and native frame-packed stereo are active together.

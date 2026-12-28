# ADR 0026: Player-space motion combat and hand presentation

- Status: accepted for engine integration and physical tuning
- Date: 2026-08-14
- Work package: WP-320

## Context

GEM reports camera-space poses, while combat direction, displayed hands, and
interaction rays need a stable player-space convention. Consuming camera axes
directly would make attack classification depend on Eye placement. The three
input profiles also need exact visual behavior without creating a second
physics or combat simulation alongside OpenMW.

Motion gestures must enter the ordinary attack start/hold/release path. They
must reject small wrist noise and rapid waggle, stop safely when optical
confidence degrades, retain a physical trigger fallback, and expose only the
attack type and charge information that the existing OpenMW mechanics need.

## Decision

Add an explicit `PlayerSpaceCalibration` boundary between WP-310 tracking and
all gameplay/presentation consumers. A valid calibration contains the Eye-space
player origin and a normalized camera-to-player rotation. It transforms
position, orientation, linear velocity, and angular velocity while retaining
sample time, tracking state, confidence, and buttons. Move profiles reject a
missing or invalid calibration; DualShock 3 passes through without requiring
one. Failure never returns untransformed Move poses as if they were usable.

WP-320 player space uses +X right, +Y up, and +Z forward. The motion classifier
operates only on already transformed poses. A positive-Z dominant stroke is a
thrust, an X-dominant stroke is a slash, and a Y-dominant stroke is a chop.
Backward Z motion is not a thrust. Classification requires all of the
following default gates:

- at least 1.25 m/s activation speed;
- at least 60 ms and 0.12 m net displacement;
- a 1.25 dominant-axis ratio;
- release below 0.45 m/s or at the 700 ms stroke bound;
- a 180 ms refractory period after a completed attack.

Charge is the peak stroke speed normalized between activation speed and 4.5
m/s. The settings are data, are range-validated, and can be physically tuned
without changing the classifier. Net displacement rather than accumulated
path length prevents back-and-forth waggle from satisfying the distance gate.

`MotionInputRouter` inserts the classifier's held state into the existing
`MoveSample::gestureAttack` field before calling `InputRouter`. Consequently,
motion and trigger input share the same attack edge state machine. Attack type
and charge remain sideband `CombatAttackMetadata` for the eventual OpenMW
adapter; they do not authorize damage, hand collision, or a parallel combat
simulation. If confidence drops during an active gesture, the classifier
releases it. A held trigger keeps the combined ordinary attack alive.

Hand presentation is profile-exact:

1. DualShock 3 displays both existing fixed viewmodel hands.
2. Move plus Navigation displays the selected tracked hand and the opposite
   fixed viewmodel hand.
3. Dual Move displays two tracked hands.

All profiles retain fixed UI panes and no head tracking. Free hands produce
confidence-gated rays in player space. The ray contract can feed the normal
world-activate, spell-aim, and fixed-UI pointer paths. Neither displayed hands
nor rays are authoritative physics colliders. The default controller-local ray
axis is -Z and remains configurable because physical GEM/controller alignment
must be measured.

## Consequences

Tests cover chop, slash, forward thrust, backward-thrust rejection, minimum
duration and net displacement, low-confidence suppression, button fallback,
cooldown, motion metadata, camera-origin conversion, profile-exact hands,
confidence-gated rays, and contract mismatch rejection. An `OMI3` trace is
encoded, decoded, and replayed through two independent motion routers with
identical results.

Release and ASan/UBSan suites pass 11/11. The same sources compile and link in
both native PPU executables with pinned PS3 GCC 13.2.0 under
warnings-as-errors. This is contract evidence, not proof of physical swing
comfort, the correct controller-local pointing axis, rendered hand alignment,
or an OpenMW attack/activate/spell/UI binding.

No new hardware package is needed for this portable checkpoint. WP-310's Move
probe remains the relevant physical acquisition test, and must still follow
the WP-400 frame-packed test due to the rolling title ID.

## Revisit trigger

Tune thresholds, camera-to-player calibration, handed anchors, and ray axis
from physical `OMI3` traces. Replace sideband metadata with the narrow full
OpenMW attack adapter once the upstream gameplay layer is compiling. WP-330
adds continuous collision-resolved ArcDash without changing these attack or
presentation contracts.

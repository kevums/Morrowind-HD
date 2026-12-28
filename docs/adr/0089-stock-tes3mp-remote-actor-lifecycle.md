# ADR 0089: Stock TES3MP remote-actor lifecycle through native RSX

## Decision

Extend the owner-GOTY stock-peer diagnostic beyond initial remote-actor
creation. After the peer mirrors the live Cell player's interior and transform,
it must leave a bounded five-second settle interval so the interpreted client
creates the initial actor. It then publishes a distinct 24-unit Y translation,
direction, and current-health value before remaining connected for 15 seconds
and stopping cleanly.

The OpenMW bridge records the actor's initial transform and dynamic stats. It
accepts the lifecycle update only after both values differ from that baseline,
the interpolated transform is applied to the OpenMW pointer, and CreatureStats
contains the expected health. The bridge then replaces the actor's OSG
provenance tag with an updated-state tag. The shared render-leaf and native RSX
resource bridges retain and count that updated provenance independently. The
disconnect gate requires actor deletion and an empty remote-player registry.

The runner inherits every WP-896 owner-world, stock-session, scene, and native
submission gate. Actor update and disconnect markers are joined to the actor
creation marker by the guest actor GUID. The stock peer's log uses a different
GUID for the RPCS3 client, so those two identities must not be conflated.

## Evidence boundary

The accepted static-interpreter RPCS3 transcript applies Y=4345.071 and health
73.250 after 42 interpolated frames, submits 21 updated remote-actor draws, and
then records one actor deletion with zero references and zero tracked players.
The inherited owner-GOTY visible-world and 1280x720 readback gates also pass,
and the original TES3MP server process remains alive.

This closes the RPCS3 remote transform, dynamic-stat, updated-native-draw, and
disconnect-removal implementation gaps. The inherited framebuffer capture
still precedes the delayed peer and does not isolate remote-actor pixels.
Long-duration multiplayer, latency behavior, and all physical scanout remain
open.

RPCS3 is implementation evidence, never physical proof. Kevin has never seen
in-game geometry on physical PS3. No WP-897 package exists and no hardware test
is requested. WP-891 v1.71 remains the frozen physical target with a pending
result. Single-player and TES3MP physical start-to-visible-world gates remain
separately open. CECHA/B work remains deferred.

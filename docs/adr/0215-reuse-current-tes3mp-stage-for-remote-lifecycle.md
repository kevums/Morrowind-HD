# ADR 0215: Reuse the exact current TES3MP stage for remote lifecycle

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1036
- Production target behavior changed: no

## Context

WP1035 proved that the exact WP1028 shared EBOOT can start TES3MP, load the
owner-supplied GOTY masters, activate `Unknown Shipwreck, Cabin`, and present a
nonblack native framebuffer in RPCS3. Remote-player creation, updates, native
submission, and removal remained separate.

The remote-actor code was already compiled into that EBOOT. WP1036 therefore
reused the WP1035 payload byte for byte; it did not add the later WP898
framebuffer A/B sentinel. Only the external Windows peer and evidence runners
changed.

The first current-image attempts exposed three harness assumptions:

1. the WP895 parser recognized the old schema-2 automatic selector but not the
   current schema-3 explicit selector;
2. loopback peer replies were misrouted through the active WSL virtual
   interface, while a peer bound to `192.168.7.5` completed the stock handshake;
3. the old peer used a nonempty cell name as readiness, although TES3MP exterior
   cells use grid coordinates and an empty name.

After correcting those assumptions, a 150-second peer followed the game through
the WP961 door into exterior cell `16,4`. The actor was created, updated to
health 73.25, and removed, but OpenMW logged
`failed to render '"player"': std::bad_alloc`; no native actor draw was
submitted. This is retained as the WP1036 late exterior control.

A probe-only 120-second mode then joined before the door action. On the exact
same target image it created one cabin actor, submitted 21 initial native
draws, applied the +24 Y/73.25-health update over 25 interpolated frames,
submitted 21 updated draws, and removed the actor and engine reference on
disconnect. The preserved server survived.

That run's auxiliary depth snapshot happened to contain zero changed pixels.
Its 1280x720 RGB cabin frame is byte-identical to the accepted WP1036 run 0002,
where the depth snapshot contained 108 changed pixels. The actor lifecycle gate
therefore composes the independently verified RGB frame with the lifecycle
markers; it records but does not require the unrelated auxiliary depth sample.

## Decision

Accept exact-current-image TES3MP remote-actor create, initial native
submission, transform/health update, updated native submission, and disconnect
removal in the shipwreck cabin as passing in RPCS3.

Keep current-image exterior remote-actor rendering open. WP1037 will isolate
the exterior `std::bad_alloc` memory boundary without changing or packaging the
frozen hardware target.

## Consequence

TES3MP now has current-image emulator evidence beyond admission and visible
world: one remote actor completes its bounded cabin lifecycle through the
shared OpenMW/RSX implementation. This does not prove a sustained session,
multiple ordinary players, exterior actor visibility, or either physical PS3
visible-world gate.

No WP1036 hardware package or hardware-test request is created. RPCS3 remains
implementation evidence only.

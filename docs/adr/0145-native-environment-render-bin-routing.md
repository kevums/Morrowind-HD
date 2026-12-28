# ADR 0145: Route PS3 sky and terrain child bins through native RSX

## Status

Accepted for WP966 as RPCS3 implementation evidence on 2026-08-24. This resolves the pale-clear environment-bin routing symptom; it is not correct exterior-rendering certification or physical-PS3 proof.

## Context

WP965 proved ordinary controller-driven travel and sustained multi-cell residency, but its exterior captures retained a pale `f5ebe0` background with hundreds of thousands of bright world pixels. The shared scene root already selected `OpenMWPS3WorldBin`, yet OpenMW explicitly assigned the sky to ordinary `RenderBin` -1 and terrain base/blend passes to ordinary `RenderBin` 0/1. Those descendant StateSets override the root bin selection. On PS3 the legacy `glDraw*` route is rejected because native draw packets are required, so sky and terrain never reached the native OSG/RSX callback.

## Decision

On PS3 only, assign sky bin -1 and terrain bins 0/1 to `OpenMWPS3WorldBin`; leave desktop render-bin types unchanged. Permit a descendant bin when its callback pointer is the same native callback installed at the root, retain exact bin ordering, and count this path separately from unsupported bins.

Emit one-time direct execution markers for the PS3 sky route, terrain route, and accepted descendant callback. Retain the accepted WP961 normal-controller cabin door route and independent 1280x720 readback as the runtime gate. Compare that post-transition frame against WP965's pinned door-transition baseline, requiring a different clear/background color, at most 100 bright world pixels, at least the baseline nonblack coverage, and no fatal, `std::bad_alloc`, or `ENOMEM` diagnostic.

## Accepted evidence

`reports/runtime/wp966-environment-bin-routing-rpcs3-0002` passes the complete gate. Its TTY transcript records sky bin -1, terrain base/blend bins 0/1, and the accepted matching descendant callback in order. Ordinary OpenMW `A_Activate` travels from `Unknown Shipwreck, Cabin` to exterior cell `(16,4)`, followed by a presentation with eighteen world draws.

The post-transition frame has SHA-256 `1ba6af2f5ab50153cd3b73667100f8a751b5ec70b4a67e1c0332828e8d82068a`. Its first RGB pixel is blue `96bbd1`, world-region bright pixels fall from the pinned WP965 baseline of 317,608 to 6, and nonblack pixels rise from 675,141 to 690,952. No fatal, bad-allocation, or ENOMEM signal is present.

Visual inspection also exposes malformed rendering that the earlier pale background obscured: stretched dark geometry and a severe yellow/orange horizontally striped band across the upper image. HUD and the Azura's Coast region label remain visible. WP966 therefore proves native environment-bin routing and removal of the overbright symptom, not coherent terrain or correct exterior scenery.

The shorter `reports/runtime/wp966-environment-bin-routing-rpcs3-0001` capture is rejected only because its 90-second post-session grace expired before the persistent-reference scan completed; it is not accepted evidence.

## Evidence boundary

RPCS3 is implementation evidence only. WP966 does not prove that single-player or TES3MP starts to a visible world on physical PS3. Those physical gates remain separate and open over their shared OpenMW engine, RSX, input, display, and content implementation; TES3MP adds its session/network layer.

WP955 v1.84 remains the only pending physical package. No WP966 hardware package was created or requested, no ICONS packaging was needed, and no CECHA/B work was started.

## Consequences

WP967 will isolate the newly visible malformed geometry. Static inspection and controlled RPCS3 variants should separate terrain base geometry, blend passes, sky geometry, vertex/index lowering, and depth/blend state before any further hardware request.

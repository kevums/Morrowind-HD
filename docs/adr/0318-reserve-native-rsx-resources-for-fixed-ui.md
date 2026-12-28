# ADR 0318: Reserve native RSX resources for fixed UI

## Context

The WP1166 physical Load session reached the engine frame/input loop and then
terminated with `Native UI packet rejected with status 9`. Status 9 was the
bridge's generic `BackendRejected` result, so it did not identify whether the
failure came from geometry upload, texture upload, or draw submission.

The shared RSX backend has 512 geometry slots and 256 texture slots. The world
resource cache was independently allowed 4096 geometry entries and 2048
texture entries, while MyGUI could retain 64 geometry resources, 128 textures,
and one dummy texture in the same backend. Nothing prevented world streaming
from consuming a slot that fixed UI needed later.

## Decision

Classify native resources as world or fixed UI. Reserve 64 geometry slots and
129 texture slots for the complete bounded MyGUI cache. Limit simultaneous
world residents to the remaining 448 geometry and 127 texture slots.

When a world upload reaches that limit, evict one deterministic round-robin
world resident and retry once. Do this only for the exact `ResidentSlots`
backend rejection; allocation, retirement-budget, address-translation, and
invalid-request failures retain their existing behavior.

Split the bridge's generic status 9 into geometry-upload, dummy-texture,
texture-upload, and draw-submit stages. Preserve status 9 in the enum for
compatibility, but include both the exact bridge stage and backend reason in a
future exception.

## Evidence

The host lowering test includes one-slot geometry and texture stress cases and
passes. The complete Cell OpenMW image compiles and links with 585 imports and
no inline save/restore branches.

RPCS3 evidence
`reports/runtime/wp1168-ui-resource-stress-rpcs3-0002` uses exact EBOOT SHA256
`4514f5f7e4c7ecddb72c9d5fb5a3403d03ee1372f292f599cdae86fe52a8ca56`.
It reaches `Unknown Shipwreck, Cabin`, submits 15 native world draws, moves the
player 40.636 units, opens inventory after world rendering, and remains alive
through the 120-second observation period with no fatal or native-UI rejection
line.

This is implementation evidence from RPCS3, not physical PS3 proof. It does
not establish that WP1166's physical status-9 crash is fixed. The magenta
physical rendering defect is separate and remains open.

## Consequences

WP1166 v1.97 remains the immutable physical benchmark installer. WP1168 is a
forward crash-hardening change and is not a replacement hardware baseline.
Single-player stable-gameplay and correctly rendered visible-world gates stay
open; TES3MP remains parked.

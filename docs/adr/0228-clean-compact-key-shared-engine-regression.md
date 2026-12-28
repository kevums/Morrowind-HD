# ADR 0228: Clean compact-key shared-engine regression

- Status: accepted emulator implementation regression
- Date: 2026-08-26
- Work package: WP-1049
- Production target behavior changed: diagnostic observers removed; WP1048 retained

## Context

WP1048 repaired exterior actor native submission while the cumulative
WP1038-WP1047 diagnostic observers were still compiled and enabled. Although
those observers were designed to preserve behavior, their logging, memory
queries, exception scopes, and sentinels changed code size and timing.

Single-player and TES3MP use the same OpenMW engine, renderer, input, display,
and content implementation. TES3MP adds a session/network layer, so the compact
key change must be regressed through two explicit runtime gates rather than
treating one mode as proof for the other.

## Decision

Remove the ten deep observers from WP1038 through WP1047, retain the WP1048
compact quaternion-key representation, rebuild the canonical Cell image, and
use that exact EBOOT in two independently staged session profiles.

The source-stack manifest hash-pins every reversed observer overlay and the
retained compact-key overlay. Both stages change only `USRDIR/EBOOT.BIN` over
their pre-existing clean session source. The resulting SELF contains all 640
imports and emits no WP1038-WP1047 deep trace record.

Accept these static-interpreter RPCS3 results:

- TES3MP: all owner-supplied masters and the visible-world gate pass; the peer
  is exterior-confirmed in cell `(16, 4)`; the actor submits 21 initial and 21
  updated native draws, applies animation and stat updates, then disconnects
  and deletes cleanly while the server remains alive.
- Single-player: all owner-supplied masters and the visible-world/readback gate
  pass; session mode is zero and the TES3MP network layer is explicitly skipped.

Neither run reports `std::bad_alloc` or a fatal line.

## Consequence

The compact-key repair is independent of the diagnostic observer stack, and
the same clean engine image passes separate RPCS3 start-to-visible-world gates
for single-player and TES3MP. The TES3MP exterior actor also reaches native RSX
submission on the clean image.

This does not prove that actor pixels are visible, that a sustained multiplayer
session works, or that either mode succeeds on physical PS3. WP1050 will capture
an actor-present framebuffer control on the clean image and test attributable
pixel contribution before any new hardware package or request.

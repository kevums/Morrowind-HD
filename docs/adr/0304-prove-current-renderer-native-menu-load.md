# ADR 0304: Prove current-renderer native-menu Load

## Status

Accepted for the RPCS3-tested PS3 base-Morrowind image. Physical PS3 validation remains open.

## Context

WP1065 proved that the authentic OpenMW/Morrowind title menu replaces the blue pre-boot selector, and WP1066 proved its New path. Load had not been repeated against the current WP1141 renderer. A first WP1142 fixture attempt followed canonical character creation, where OpenMW correctly refuses quicksave, so it could not provide a menu-load fixture.

## Decision

Keep OpenMW's save restriction intact. Produce one explicitly diagnostic, post-character-generation fixture by starting `Unknown Shipwreck, Cabin`, saving once, and preserving the resulting 16,347-byte `Autosave.omwsave`. Stage that file beside the exact same WP1141 EBOOT, remove automated input routes, restore `skip-menu=false`, and select Load through the visible authentic title menu.

Accept the Load gate only when the transcript reads and loads that save exactly once, reconstructs `Unknown Shipwreck, Cabin`, emits positive native-world draws and geometry uploads, and records no nonrecoverable fatal. The accepted run subsequently reaches `Azura's Coast Region (16, 4)` and visibly settles on terrain, water, shipwreck structure, rocks, HUD, and the repaired atmosphere gradient. Its automatic PPM was captured on the first pre-settle frame and is not used to claim settled geometry.

Both wrappers report a nonzero generic-runner exit because the exact RPCS3 process was deliberately stopped after the required evidence was preserved. WP1142's stronger post-run gates pass; no peaceful-shutdown claim is made.

## Consequences

The authentic menu's Boot, New, and Load paths now have RPCS3 implementation evidence. This does not yet prove ordinary UI-driven Save, broad gameplay, options integration, or physical PS3 behavior. Base single-player remains first priority, and TES3MP-specific work stays parked.

## Evidence boundary

The Codex application restart did not alter the branch or EBOOT. Grey during a cold new RPCS3 EBOOT remains distinguishable from the fixed WP1141 atmosphere alpha defect. WP1142 is emulator evidence only and does not close the physical single-player or separately parked TES3MP visible-world gates.

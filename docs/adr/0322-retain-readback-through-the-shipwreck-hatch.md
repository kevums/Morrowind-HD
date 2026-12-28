# ADR 0322: Retain readback through the shipwreck hatch

## Status

Accepted for the RPCS3 implementation boundary. Physical PS3 behavior and broad-world completeness remain open.

## Context

WP1176 proved that the exact WP1175 image renders the loaded shipwreck cabin after its opening fade and that normal host-controller A transitions to `Azura's Coast Region (16, 4)`. Its diagnostic readback allocation was released after the cabin capture, so the transition transcript alone could not prove exterior pixels.

## Decision

Keep the exact WP1175 EBOOT and enable only the existing WP961 door-transition sentinel. The first WP800 readback is retained rather than released; the existing SDL controller press/release route invokes OpenMW action 9, writes the exterior-ready marker, and captures the presented buffer after the transition.

Accept the immediate-exterior pixel gate because the 1280x720 readback contains 917,144 nonblack pixels, 691,191 of them in the world region, plus 520,625 varying depth pixels. Visual inspection identifies shipwreck deck and rails, water, land, multiple rocks, sky, HUD, and the Azura's Coast label. No fatal or native UI rejection is present.

Pair WP1177 with WP1176 for input interpretation: WP1176 used normal host-controller A for the same hatch transition; WP1177 used the existing diagnostic-generated SDL controller event so it could synchronize the retained capture. Neither is physical controller evidence.

## Consequences

The immediate cabin-to-exterior visible-world path is closed in RPCS3 without changing the Cell image. The frame is dominated by nearby rocks and proves neither buildings nor foliage, so the user's blank-beyond-the-bridge concern remains open. The next gate is ordinary controller movement and camera input to a settled populated Seyda Neen view. No hardware package or request is warranted yet, and TES3MP stays parked.

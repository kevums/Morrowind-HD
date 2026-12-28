# ADR 0323: Revalidate multi-cell roaming on the current menu image

## Status

Accepted for the RPCS3 implementation boundary. Physical PS3 behavior, exterior structures, the distant background, and broad-world completeness remain open.

## Context

WP1176 proved delayed cabin pixels on the exact WP1175 image, and WP1177 retained populated exterior pixels after the shipwreck hatch. That immediate view was rock-dominated and did not answer whether the current authentic-menu image could stream ordinary world content beyond the shipwreck corridor.

## Decision

Keep the exact WP1175 EBOOT and enable only the existing WP965 multi-cell roaming sentinel on top of WP1177. Select Load from the authentic title menu, traverse the hatch, and route existing SDL left-stick X-axis events through OpenMW movement. Do not write the player position, teleport, or invoke the engine console.

Accept the multi-cell roaming gate because the ordered route crossed from Azura's Coast cell `(16,4)` into `(15,4)` and returned to `(16,4)`. The outbound and return displacements were 3,515.837841 and 2,568.495993 units, respectively. Their distinct 1280x720 readbacks contained 679,763 and 691,199 nonblack world-region pixels, and neither the transcript nor wrapper contained a fatal or native UI rejection.

Visual inspection identifies textured rocks and terrain outbound, then ground-cover foliage, textured terrain, shoreline or water, and a ship edge on return. This narrows the blank-beyond-the-bridge concern: the streamed exterior is not wholly blank. It does not close that concern because no building is visible and the distant sky or background remains flat grey.

The generic base runner ended incomplete only because RPCS3 was deliberately stopped after collecting both endpoint captures. The WP1178 wrapper independently validates the ordered route, no-shortcut marker, two varied passing readbacks, and zero-fatal boundary.

## Consequences

Terrain, water, rocks, and foliage beyond the immediate shipwreck corridor are now implementation evidence on the unchanged current image. The next RPCS3 gate is an ordinary controller and camera route to an attributable exterior structure while explicitly retaining the flat-grey background defect if it remains. No hardware package or request follows from this emulator-only result, and TES3MP stays parked.

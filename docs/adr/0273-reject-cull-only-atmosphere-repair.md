# ADR 0273: Reject cull-only atmosphere repair

## Decision

Do not accept cull-disable alone as the production atmosphere repair. WP1109
makes only pass 0 two-sided while retaining its source alpha blend. The normal
Seyda Neen panorama remains blank behind otherwise visible terrain, buildings,
dock structures, and an NPC.

The next candidate will make atmosphere pass 0 both two-sided and opaque.
Cloud pass 2 retains its captured back-cull and alpha-blend state; non-sky world
packets retain their source state.

## Evidence

The compiled host contract records atmosphere source cull `back` lowered to
`none`, while clouds remain `back`. RPCS3 records exactly one release-default
WP1109 repair marker and completes the single-player route with no fatal or
allocation failures. Its 1280x720 panorama contains 48,766 exact blank
background pixels at `RGB(245,235,224)` and zero pixels of WP1108's production
sky blue `RGB(117,160,215)`.

WP1108 wrote that sky blue over 100,406 LEQUAL pixels and 102,119 depth-disabled
pixels when both culling and blending were disabled. WP1109 preserves cull-off
but restores the source alpha blend and produces no sky blue. Alpha blending is
therefore the remaining isolated discriminator; source alpha itself is not yet
claimed.

RPCS3 is implementation evidence only. No WP1109 hardware package is created
or requested. Broad-world coverage, foliage, physical single-player
start-to-visible-world, and the separate deprioritized TES3MP gate remain open.

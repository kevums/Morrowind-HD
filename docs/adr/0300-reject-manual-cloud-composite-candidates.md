# ADR 0300: Reject the first manual cloud-composite candidates

## Status

Accepted as RPCS3 implementation evidence. Neither candidate is promoted. Physical PS3 validation remains open.

## Context

WP1137 proved that the current cloud draw reaches RSX but changes the final X8 framebuffer by only one or two color levels. WP1138 tests whether reconstructing source-alpha composition inside the sky fragment program can recover useful cloud contrast while hardware blending is disabled.

The first candidate used the fog color as its destination. That is the pale horizon clear, not the blue atmosphere already written by sky pass 0, so it made the whole sky off-white. The corrected candidate caches the current-frame pass-0 atmosphere color and passes it to the fragment program. Both candidates are release-disabled, and the corrected control/candidate pair uses the exact same EBOOT.

## Decision

Reject both candidates and leave ordinary release behavior unchanged. The corrected candidate preserves all 469 world draws, depth occlusion, and an average simulation cadence above 40 FPS, but it does not restore visible cloud texture. It replaces the control's 18,123 two-LSB tint pixels with only 4,249 pixels one blue level away from the exact atmosphere background.

The result also excludes missing environment geometry as the owner of this flat field: the captured frame contains terrain, a tree, rocks, ship, water, foliage, rope, and dock geometry. WP1123 and the matched WP1124 desktop reference already proved that the fog-colored open-water backdrop is normal OpenMW behavior. The remaining mismatch is the PS3's flat pass-0 atmosphere and sharp transition into that backdrop, where desktop OpenMW uses the sky dome's vertex alpha to produce a gradient. A release-disabled manual atmosphere/fog composition becomes the next directly testable renderer boundary; the manual cloud path must not be promoted merely because it changes pixels.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove the current renderer on physical PS3, broad-world completeness, the physical single-player visible-world gate, or the separately parked TES3MP visible-world gate.

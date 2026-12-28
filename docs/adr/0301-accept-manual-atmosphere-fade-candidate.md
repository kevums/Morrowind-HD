# ADR 0301: Accept the manual pass-0 atmosphere-fade candidate

## Status

Accepted as a release-disabled RPCS3 candidate. Ordinary-source promotion and physical PS3 validation remain open.

## Context

The locked WP1124 stock OpenMW desktop reference proves that the fog-colored open-water backdrop is normal, but it also shows a cloud texture and a smooth atmosphere/fog gradient. The current PS3 pass-0 sky writes a flat blue field because the original source-alpha blend is ineffective on the X8 main display and the defensive WP1111 path disables that hardware blend.

WP1139 uses the sky dome's ordinary vertex alpha to compose the pass-0 atmosphere emission over the same weather fog color inside the fragment program. It is enabled only by `wp1139-atmosphere-manual-fade.enabled`. The control and candidate use the exact same EBOOT and differ only by that sentinel.

## Decision

Accept the candidate for release-default promotion. In a clean 280-by-300 sky crop, the control has two colors and is 99.75% one flat blue. The candidate has 209 colors and a monotonic blue-to-fog gradient. At the exact old clear-buffer boundary, the control jumps by `(128,75,9)` color levels while the candidate reaches the clear color continuously with a `(0,0,0)` step.

Both runs submit 469 world draws, preserve the populated exterior and depth occlusion, contain no fatal or allocation failure, and average 41.08 and 41.81 simulated FPS. The candidate corrects atmosphere appearance; it does not restore the separately ineffective cloud texture.

Promotion must use OpenMW's exact atmosphere alpha (`materialEmission.a * passColor.a`) and be verified without a sentinel on the ordinary single-player route.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove the current renderer on physical PS3, broad-world completeness, the physical single-player visible-world gate, or the separately parked TES3MP visible-world gate.

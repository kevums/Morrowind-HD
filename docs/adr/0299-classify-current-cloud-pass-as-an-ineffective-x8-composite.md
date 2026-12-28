# ADR 0299: Classify the current cloud pass as an ineffective X8 composite

## Status

Accepted as RPCS3 implementation evidence. Physical PS3 validation remains open.

## Context

The current marsh-facing frame contains ship, water, terrain, rocks, trees, and ground cover, but its sky is visually flat. Earlier sky work proved that OpenMW traverses native atmosphere pass 0 and cloud pass 2. That evidence predated the current cumulative world image and did not prove how much the current cloud draw survives in the final framebuffer.

WP1137 reuses the exact WP1135 EBOOT and world/camera/content stage. Its diagnostic variant adds only `wp1002-suppress-clouds.enabled`, which filters cloud pass 2 while preserving atmosphere pass 0. A fresh control, suppressed variant, and repeat control all follow the ordinary single-player cabin-to-exterior route and capture the same late 720p marsh view.

## Decision

Classify cloud pass 2 as present but effectively invisible in the current X8 display path. The two controls independently produce 18,177 and 18,158 pixels in three exact tint values that differ from the flat atmosphere by only one or two color levels. Both tint sets are confined to the top 52 rows. Suppressing pass 2 removes all three tint values and expands the exact `(117,160,215)` atmosphere background by more than 18,000 pixels.

This result excludes missing scenery geometry as the owner of the flat sky. It also reproduces the earlier cloud finding on the current cumulative terrain/scenery image: texture traversal reaches the native draw, but the X8 source-alpha composite does not preserve useful contrast.

The next experiment may manually composite the source cloud color and alpha against the fog-colored sky background with hardware blending disabled, behind a release-disabled sentinel. Promotion requires clear textured cloud contrast, preserved geometry/depth occlusion, no full-frame corruption, and no material cadence or memory regression.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not prove current rendering on a physical PS3. It does not complete broad-world rendering, the physical single-player visible-world gate, or the separately parked TES3MP gate.

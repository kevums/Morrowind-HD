# ADR 0085: First-class 720p stereo layouts

## Decision

Frame-packed, frame-sequential, and side-by-side output are distinct display
profiles with a shared stereo draw-routing path. They are not menu aliases.

- Frame-packed uses a 1280x1470 scanout containing two 1280x720 eyes and the
  required 30-row HDMI blanking interval in one presentation per pair.
- Frame-sequential uses a 1280x720 scanout and alternates full-resolution left
  and right eyes in two 60 Hz presentations per 30 Hz stereo pair.
- Side-by-side renders two full-resolution logical eyes, then composes them
  into the left and right 640x720 halves of one 1280x720 presentation.

OpenMW continues to produce its horizontal-split stereo traversals. The native
RSX backend maps those traversals into two eye targets, duplicates fixed UI at
zero disparity, and performs the profile-specific final composition. Stereo
depth applies to every stereo profile. Saved pre-game records advance to
version 4 while decoding versions 1 through 3 with their original bit layout.

## Evidence boundary

The Cell runtime and full OpenMW image link. RPCS3 executes mono, side-by-side,
and frame-sequential presentation contracts with no rejected cadence or frame
lifecycle requests. RPCS3 cannot certify the PS3 HDMI frame-packed mode.

No physical PS3 run has displayed in-game geometry, in single-player or
TES3MP. This decision creates no hardware package and makes no physical visual,
comfort, performance, Move-tracking, or gameplay claim.

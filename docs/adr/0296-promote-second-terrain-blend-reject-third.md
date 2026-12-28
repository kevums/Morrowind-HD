# ADR 0296: Promote the second terrain blend layer and reject the third

- Status: Accepted
- Date: 2026-08-30
- Work packages: WP-1132 and WP-1133

## Context

WP1131 restored 31 first-layer terrain-blend submissions and left 46 of 77 leaves fail-closed. The older small-radius route had reviewed second- and third-layer contracts, but the wider 4096-unit panorama encounters more terrain patches and needed a fresh visual boundary.

## Decision

Test the second and third markers cumulatively with the exact WP1131 executable, then isolate the second marker while enabling the fail-closed deep census. Promote the second layer only. Reject the third-layer combination because it creates a visible frame regression. Keep third and deeper leaves fail-closed until the exact rogue draw or state is identified.

## Verification

The first-layer control submits 31 of 77 blend leaves. Adding only the second layer submits 54 and rejects 23. The late frame remains clean and populated at 920,837 nonblack pixels and 690,712 world-region pixels. Average simulation cadence is 40.77 updates per second versus 40.48 for the first-layer control, with no fatal, `CELL_ENOMEM`, or `std::bad_alloc`.

Adding the third layer increases submissions to 68 and leaves nine rejected, but it introduces two saturated 64-pixel horizontal streaks in the sky. The first-only and second-only frames contain zero saturated pixels in the same bounded sky region; the third-layer frame contains 128. The deep census observes both layer-three and layer-four contracts. The remaining nine are conservatively classified as fourth-or-deeper because the current diagnostic only names layers three and four explicitly.

## Consequences

First and second terrain-blend layers move forward. Third and deeper layers remain fail-closed. WP1134 should identify the exact third-layer draw/state responsible for the streak before accepting any further blend coverage.

The pale horizon remains separate: terrain blending only shades existing terrain and cannot create missing distant surfaces or a missing native sky route. This is RPCS3 implementation evidence only; no hardware package is created or requested, and the physical single-player and separate TES3MP gates remain open.

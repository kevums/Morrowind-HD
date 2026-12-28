# ADR 0204: Reject ordinary A8 promotion after scanline corruption

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1025
- Production behavior changed: no

## Context

WP1024 proved that the exact production cloud draw on a same-storage A8 surface
matches standard source-alpha blending within one 8-bit level. That result made
`A8R8G8B8` a candidate main-display repair, but it did not exercise an ordinary
frame without injected cloud draws or clears.

WP1025 used one hash-identical Cell artifact for matched ordinary X8 and A8
runs. The stage trees have the same owned content and sentinels except for the
A8 main-display selector. Neither stage enables a WP1017-WP1024 cloud
diagnostic, and the A8 marker confirms zero injected draws, clears, or
submission readbacks.

## Decision

Reject promotion of the ordinary A8 candidate. Both routes pass RPCS3 startup,
content, exterior travel, presentation, and readback gates with zero fatal or
ENOMEM lines, but the presented A8 exterior frame is visibly and measurably
corrupt across the top scanlines.

The A8 frame contains 22,291 pixels with channel spread at least 192 and 2,255
fully saturated primary pixels in bounds `[0,1,1023,133]`. The matched X8 frame
contains zero pixels in both categories. The frames differ at 912,416 of
921,600 pixels, so the A8 candidate is not an acceptable ordinary production
path despite its correct isolated blend equation.

## Consequence

WP1026 will passively capture the main display immediately before and after the
single ordinary A8 cloud draw. It will inject no duplicate draw. This will
determine whether the high-chroma scanlines are produced by the ordinary cloud
submission or later presentation/UI work.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

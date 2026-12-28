# ADR 0200: Measure compiled sky alpha after the late-blend negative

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1021
- Production behavior changed: no

## Context

WP1020 found a same-run production blend no-op despite material calculated
alpha and RGB. WP1014 had produced blend-on pixels when blend enable was issued
after a production fragment-program bind, leaving late blend-enable ordering as
an independently testable hypothesis.

## Decision

Accept WP1021 as a negative repair result. Its control reproduces blend enable
before the repeated production fragment-program and texture bind. Its variant
adds one `rsxSetBlendEnable(GCM_TRUE)` after that bind and changes no other
render state.

The control changes 51,587 pixels through row 53 by at most one channel level.
The reasserted draw changes 50,995 pixels, all inside the same control set, by
at most one additional level. The cumulative result retains exactly the same
51,587-pixel set and reaches a maximum delta of two. This is continued subtle
accumulation, not material cloud restoration.

Do not claim the late command has zero effect independent of the duplicate
draw; that would require an A/A/B duplicate-draw control. The current result is
sufficient to reject late blend enable alone as a production repair.

The next higher-value boundary is the alpha channel actually written by the
compiled production `sky_fpo`. WP1020 calculated expected alpha with a separate
diagnostic shader and captured production RGB, but its PPM readback discarded
the framebuffer alpha byte. Capture that actual channel with blending disabled
before changing blend factors, equations, or shader source.

## Consequence

WP1022 will add a release-disabled raw-alpha readback for an unmodified
production `sky_fpo` draw. No hardware package or hardware test is requested.

RPCS3 remains implementation evidence only. Single-player and TES3MP retain
separate physical start-to-visible-world gates over shared engine and renderer
infrastructure.

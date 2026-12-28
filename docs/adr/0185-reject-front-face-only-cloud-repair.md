# ADR 0185: Reject front-face-only cloud repair

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1006
- Production behavior changed: no

## Context

WP1005 proved that inverting the pass 2 cloud front winding changes the CPU
classification from 21 back-culled triangles and zero raster candidates to 21
front-facing alpha-bearing candidates. Its framebuffer comparison could not be
attributed because the two launches used different weather time, texture alpha,
and UV phase. We needed a comparison in one `submitSky` call with every dynamic
input frozen.

## Decision

Add a release-disabled WP1006 sentinel at the native RSX backend. For the first
pass 2 cloud packet only, submit the unchanged back-culled control, synchronously
read back the display, invert only the RSX front face, submit the exact same
packet again, and immediately read back the same display. Keep geometry,
texture, shader, matrices, blend/depth state, atmosphere, target, and camera
unchanged. Stream the 1280x720 readbacks in 199-row bands through one 1 MiB
mapped allocation and release it before returning.

The initial 300x100 ROI iteration is retained as an inconclusive miss. The
accepted iteration covers the entire 1280x720 framebuffer.

## Result

The accepted RPCS3 run reaches exterior grid `(16,4)` with 11 post-transition
world draws, no fatal line, and no Cell ENOMEM. Both full-frame captures succeed,
their runtime FNV-1a hashes match the independent host calculation, and the
formal verifier passes all 11 gates.

The control and front-face-compensated images are byte-identical: zero of
921,600 pixels change, their FNV-1a hash is `597f2949b08a260f`, and their SHA-256
is `549debc5e351665bd2b65a13ec506d3c5a90026d1fc2f99c383c18c5aa13839f`.
This rejects front-face inversion alone as a cloud framebuffer repair. WP1005's
raster-candidate result remains valid, but it is not sufficient evidence that
RSX generated fragments.

## Consequence

Do not adopt the WP1005 front-face inversion in production. The next bounded
test must distinguish RSX cull-state behavior from later depth/fragment gates by
redrawing the exact same packet with culling disabled and comparing same-frame
full-display readbacks.

RPCS3 remains implementation evidence only. WP1006 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates over their shared renderer infrastructure.

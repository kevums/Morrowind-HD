# ADR 0201: Measure production sky alpha on a sentinel-only A8 surface

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1022
- Production behavior changed: no

## Context

WP1020 showed that an exact production blended cloud draw on the ordinary
`X8R8G8B8` main surface changed no pixels even though a separate diagnostic
shader calculated material alpha. WP1021 ruled out one late blend-enable
reassertion as a material repair. The remaining uncertainty was whether the
compiled production `sky_fpo` actually emitted useful alpha.

WP1022 run 0001 is rejected. It read the most-significant byte of the ordinary
`X8R8G8B8` surface, where that byte is fixed to 255, and therefore did not
measure framebuffer alpha despite its original marker label.

## Decision

Accept only WP1022 run 0002. While its release-disabled sentinel exists, the
main display surface alone is rebound over the same 32-bit storage as
`A8R8G8B8`; every ordinary build and every non-main surface remains
`X8R8G8B8`.

The diagnostic first captures RGB and alpha, clears only alpha to zero, and
captures both again. All 921,600 alpha pixels become zero while RGB remains
bit-identical, validating both the A8 binding and channel-selective readback.
It then draws the same packet with unmodified production `sky_fpo`, source
texture, blending disabled, depth `LEQUAL` with writes disabled, back-face
culling, and source scissor.

The production draw changes 385,785 RGB pixels and writes nonzero alpha to
384,463 of them. Its alpha spans every quantized value from 0 through 255. The
remaining 1,322 RGB pixels write alpha zero, and there are no alpha-only pixels.
This rules out missing, zero, or constant production shader alpha.

Do not yet claim the main-surface format causes the blend failure. The next
test must repeat an exact production blended draw on the sentinel-only A8
surface and compare it with the accepted WP1020 X8 no-op.

## Consequence

WP1023 will isolate only the surface-format boundary in RPCS3. No production
repair, hardware package, or hardware test is authorized by WP1022.

RPCS3 remains implementation evidence only. Single-player and TES3MP retain
separate physical start-to-visible-world gates over shared engine and renderer
infrastructure.

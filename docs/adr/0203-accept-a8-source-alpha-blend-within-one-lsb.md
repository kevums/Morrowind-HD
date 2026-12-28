# ADR 0203: Accept A8 source-alpha blending within one LSB

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1024
- Production behavior changed: no

## Context

WP1023 showed a material change on the first cloud draw after a same-storage
`X8R8G8B8` to `A8R8G8B8` transition, but it did not capture the surface between
the rebind and draw. The change could therefore have been an RPCS3 surface
cache/import effect rather than blending.

WP1022 had already captured unmodified production sky RGB and alpha on the
same pre-frame now observed by WP1024. Those planes permit a direct standard
`SRC_ALPHA / ONE_MINUS_SRC_ALPHA` reference without reconstructing shader
alpha from separate diagnostic inputs.

## Decision

Accept WP1024 run 0001. Rebinding the same storage from X8 to A8 changes zero
RGB pixels. After the first exact production A8 cloud draw, 330,486 pixels
change with bounds `[0,0,1279,273]` and maximum channel delta 38. Rebinding the
result back to X8 also changes zero RGB pixels. The material result is therefore
caused by the A8 draw, not by either format rebind.

The standard reference built from WP1022 production RGB and alpha predicts
330,662 changed pixels with identical bounds. Across all 385,785 production-
covered pixels, 295,437 are bit-exact, maximum channel error is one 8-bit level,
and mean absolute channel error is 0.08963. Accept this as source-alpha
compositing within one-LSB quantization tolerance in RPCS3.

## Consequence

WP1025 will test an ordinary main-display A8 production path without any
diagnostic draw, clear, or readback inside the cloud submission. This is the
next gate before selecting a production repair.

RPCS3 remains implementation evidence only. No hardware package or hardware
test is requested. Single-player and TES3MP retain separate physical
start-to-visible-world gates over shared engine and renderer infrastructure.

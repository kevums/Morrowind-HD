# ADR 0195: Adopt late cloud depth-state reassertion

- Status: accepted RPCS3 production repair
- Date: 2026-08-25
- Work package: WP-1016
- Production behavior changed: yes, state order only

## Context

WP1015 proved that reissuing the already-intended depth-test enable and
`LEQUAL` after the production fragment program and texture are bound activates
the cloud contribution. Its exact A/B changed no other render state.

## Decision

In the ordinary native sky fallback draw, after all production program,
texture, constant, and vertex-array binding is complete, reassert depth-test
enable and `LEQUAL` immediately before `drawSky()`. Retain disabled depth
writes, source culling and scissor, the production shader and texture, and the
source-alpha blend contract.

The ordinary WP1016 RPCS3 cabin-to-exterior route passes in 365.212 seconds
with zero fatal or ENOMEM lines. The stage contains no causal rendering
diagnostic sentinel. Both sky passes reach the backend, the pass-2 cloud keeps
65 vertices and 336 indices, and the standard native-world frame is
byte-identical to the accepted WP1015 baseline.

## Consequence

The state-order repair is adopted. This run proves integration and ordinary
route stability, but its standard frame does not isolate a single cloud draw.
Before claiming correct cloud pixels, passively capture the framebuffer
immediately before and after one ordinary repaired cloud submission without
changing any render state.

RPCS3 remains implementation evidence only. WP1016 creates no hardware package
or hardware-test request.

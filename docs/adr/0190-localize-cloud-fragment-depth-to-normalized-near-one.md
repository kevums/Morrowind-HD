# ADR 0190: Localize cloud fragment depth to normalized near-one values

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1011
- Production behavior changed: no

## Context

WP1010 proved that the pre-cloud Z24S8 surface is entirely max clear and that
CPU-projected cloud depth should pass `LEQUAL`. A raw/fixed-point RSX fragment
depth or other scale mismatch could still explain rejection.

## Decision

Retain the exact pass-2 vertex program, geometry, indices, MVP, viewport, and
scissor. For one release-disabled draw, disable depth, culling, and blending and
replace only the fragment program. Encode live `WPOS.z` as
`R=clamp(z)`, `G=clamp(z/256)`, and `B=clamp(z/16777215)`.

The accepted readback changed 386,272 pixels. Every changed pixel was either
RGB `(254,1,0)` or `(255,1,0)`. The fragment depth is therefore normalized and
extremely near 1.0; it is not raw D24 or a large fixed-point value.

## Consequence

Do not adopt a scale conversion or unconditional depth disable. Eight-bit
normalized output cannot distinguish exactly 1.0 from a small positive
overshoot because the red channel saturates. The next probe must use high-gain
encodings centered around 1.0, after which a compare-function lattice can
separate equality/overshoot from state mismatch if necessary.

RPCS3 remains implementation evidence only. WP1011 creates no hardware package
or hardware-test request.

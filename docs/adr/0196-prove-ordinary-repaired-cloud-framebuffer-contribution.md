# ADR 0196: Prove ordinary repaired cloud framebuffer contribution

- Status: accepted RPCS3 passive diagnostic
- Date: 2026-08-25
- Work package: WP-1017
- Production behavior changed: no

## Context

WP1016 integrated the late depth-state repair and passed the ordinary route,
but its standard frame did not isolate one cloud submission. Correct cloud
pixels could not yet be claimed.

## Decision

Under one release-disabled sentinel, capture the main framebuffer immediately
before and after the first ordinary pass-2 repaired cloud draw. Do not change
render state and do not issue a duplicate draw. Retain the production shader,
source texture, source alpha blend, back-face culling, source scissor, and
enabled `LEQUAL` depth with writes disabled.

The single ordinary draw changes exactly 5,346 pixels over `x=0..1279`,
`y=0..46`. All changed pixels have the same RGB delta `(0,-1,-1)`. This exactly
matches WP1015's repair A/B, now without any state-changing diagnostic or
duplicate draw.

## Consequence

An ordinary repaired production cloud draw contributes real framebuffer pixels
in RPCS3. This proves the repair effect and closes the zero-cloud-contribution
gap. It does not prove visually correct clouds: the one-level contrast must be
explained against the source texture alpha, sky opacity, vertex alpha, material
emission, and shader blend equation before appearance can be certified.

RPCS3 remains implementation evidence only. WP1017 creates no hardware package
or hardware-test request.

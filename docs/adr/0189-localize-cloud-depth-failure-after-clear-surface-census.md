# ADR 0189: Localize cloud depth failure after a clear-surface census

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1010
- Production behavior changed: no

## Context

WP1008 proved that disabling depth exposes cloud pixels. WP1009 preserved the
desktop `LEQUAL`, `[0,1]`, write-disabled contract because the live PS3 packet
agrees with it. Prior depth writes remained a possible explanation for total
cloud rejection.

## Decision

Capture the exact main-display Z24S8 attachment immediately before cloud pass
2, without changing draw state. Stream the full 1280x720 surface through a
bounded 1 MiB allocation and separately census the y=0..266 band where WP1008
observed the depth-disabled pixel delta. Compare it with the same packet's CPU
projected cloud depth.

The accepted RPCS3 run found all 921,600 depth pixels at max clear
`0xFFFFFF`; all 341,760 pixels in the affected band were also max clear. The
cloud's 32 positive-W vertices project to window depth
`0.961286724..0.999483705`, which should pass source `LEQUAL` against that
surface.

## Consequence

Prior depth writes and ordinary scene occlusion do not explain the rejection.
Do not disable production sky depth or flip the compare direction. The next
diagnostic must observe the live RSX fragment depth/coordinate convention by
encoding cloud fragment `WPOS.z` into color while retaining the exact pass-2
geometry and MVP.

RPCS3 remains implementation evidence only. WP1010 creates no hardware package
or hardware-test request.

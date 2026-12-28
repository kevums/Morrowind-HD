# ADR 0193: Localize cloud failure to late depth-state ordering

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1014
- Production behavior changed: no

## Context

WP1013 proved that the live cloud geometry passes `LESS` and `LEQUAL` against
the clear depth surface. The remaining candidates were the production sky
fragment program, source texture, alpha output, blend interaction, or state
ordering after the program and texture are bound.

## Decision

Retain the production sky fragment program and bound cloud texture. Draw four
320-pixel bands crossing `LEQUAL` versus disabled depth with source-alpha blend
enabled versus disabled. Keep depth writes disabled and culling disabled. Each
band reissues its depth state after the production fragment and texture are
already bound.

Every condition produces substantial colored output: 58,079 changed pixels for
`LEQUAL` plus blending, 97,603 for `LEQUAL` without blending, 69,421 for depth
disabled plus blending, and 95,239 for depth disabled without blending. The
production fragment, texture, and alpha blend therefore all work, and `LEQUAL`
also works after its state is reasserted late.

WP1007 showed that a cull-only redraw changed zero pixels. WP1008 showed that a
late depth-disable command activated production pixels. Combined with WP1013's
correct comparison lattice, the remaining boundary is the ordering of the
intended depth-test enable and `LEQUAL` commands relative to fragment-program
and texture binding.

## Consequence

Do not replace the sky shader, texture, blend equation, compare function, or
source depth contract. The next A/B may change only a late reassertion of depth
test enable and `LEQUAL` immediately before drawing the production cloud. If it
activates pixels, the same state-preserving reassertion is the smallest
production repair candidate.

RPCS3 remains implementation evidence only. WP1014 creates no hardware package
or hardware-test request.

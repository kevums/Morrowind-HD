# ADR 0208: Reject instrumented finish A/B as causal proof

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1029
- Production behavior changed: no

## Context

WP1028 reproduced 290 high-chroma pixels when the finish selector and its CPU
instrumentation were both absent. WP1029 matched the pre-draw stdout record and
post-draw marker write across one no-finish control and one finish variant. The
same EBOOT, content, route, A8 surface, and marker shape were used; the intended
RSX difference was one `rsxFinish`.

Both accepted frames contain zero high-chroma and zero saturated-primary pixels.
Both routes pass in nearly identical elapsed time with zero fatal or Cell ENOMEM
lines.

## Decision

Reject WP1029 as proof that finish suppresses the corruption. The common CPU
instrumentation already suppresses the prior signature in the no-finish
control, so the finish effect is not observable in this A/B.

Retain the timing-sensitive failure and do not promote A8 or finish. WP1030 will
execute a silent same-binary A/B: both modes will omit boundary stdout and marker
I/O, and the sole dynamic difference will be the finish call. Selection will be
proven by stage metadata, source structure, and the ordinary cloud packet that
already reaches the native backend.

## Consequence

If the silent control reproduces the signature while the silent finish variant
is clean, finish can advance as a production candidate. Any other outcome keeps
the repair open and requires a different synchronization probe or repeated
sampling.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

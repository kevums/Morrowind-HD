# ADR 0206: Require a same-binary control before selecting A8 finish

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1027
- Production behavior changed: no

## Context

WP1026 removed WP1025's A8 high-chroma corruption while inserting transfer and
finish barriers during nominally passive frame captures. WP1027 isolated one
operation: a single `rsxFinish` immediately before the ordinary cloud draw. It
used no transfer, readback, clear, duplicate draw, or render-state change.

The accepted WP1027 route reached exterior grid `(16,4)`, presented 11
post-transition world draws, and completed with zero fatal or Cell ENOMEM lines.
Its final frame has zero high-chroma and zero saturated-primary pixels, compared
with 22,291 and 2,255 respectively in WP1025.

## Decision

Accept that one finish was sufficient to suppress the WP1025 corruption
signature in the WP1027 run. This strengthens the synchronization hypothesis
and shows that transfer/readback is not required for suppression.

Do not select finish-before-cloud as a production repair yet. WP1025 and WP1027
used different linked executables and separate runs, so a timing-sensitive or
stochastic failure could produce the same observation. WP1028 must use the
WP1027 EBOOT for a finish-disabled A8 control and compare it against the already
accepted finish-enabled run.

## Consequence

If the same-binary disabled control reproduces the signature, the finish barrier
becomes a causal production candidate whose placement and cost can be tested.
If it does not, repeated or tighter A/B evidence is required before changing the
ordinary renderer.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

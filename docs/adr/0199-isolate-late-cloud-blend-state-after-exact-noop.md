# ADR 0199: Isolate late cloud blend state after an exact no-op

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1020
- Production behavior changed: no

## Context

WP1019 measured material, aligned texture and vertex alpha inputs, but did not
measure the final sky parameters or a same-run production blend result. The
first WP1020 run captured final parameters and RGB, but lacked a same-run
blended-production image and therefore could not exclude cloud animation and
scene timing from a cross-run comparison.

## Decision

Accept WP1020 run 0002 and classify run 0001 as incomplete. Run 0002 captures
the pre-frame, a production `sky_fpo` draw with blending enabled, the exact
runtime parameter/final-alpha plane, and unmodified production RGB with
blending disabled from one packet and one emulator run.

The pre-frame and blended-production frame are byte-identical: zero pixels and
zero RGB bytes changed. This is not explained by weak inputs. `textureWeight`
and opacity are both 1.0, exact final alpha is nonzero on 320,342 pixels, and
the exact production RGB contains 6,815 colors on the 385,785-pixel aligned
parameter region. A CPU source-alpha reference predicts 236,523 changed pixels
with a maximum channel delta of 30.

Do not change production blending yet. WP1014 already showed blend-on output
when blend enable was emitted after the production fragment-program bind,
whereas WP1020's no-op enables blending before repeating the production
fragment-program and texture bind. Test that ordering hypothesis by changing
only a late `rsxSetBlendEnable(GCM_TRUE)` command in a same-submit A/B.

The exact production draw also covers an additional 89,755 pixels through row
517 beyond the parameter plane. Record this as a secondary fragment-program
coverage-order effect; do not erase it through an unrelated repair.

## Consequence

WP1021 will isolate late blend-enable ordering with identical program, texture,
geometry, depth, cull, scissor, and blend factors. It remains a release-disabled
RPCS3 diagnostic. No hardware package or hardware test is requested.

RPCS3 remains implementation evidence only. Single-player and TES3MP retain
separate physical start-to-visible-world gates over their shared engine and
renderer implementation.

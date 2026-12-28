# ADR 0198: Measure exact cloud final output after the input contradiction

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1019
- Production behavior changed: no

## Context

WP1017 proved only a 5,346-pixel, one-level ordinary cloud contribution. WP1018
found no global asset, opacity, emission, shader-equation, or blend-contract
reason for that subtle result. Fragment-local texture and vertex inputs remained
unmeasured.

## Decision

Accept WP1019's corrected immutable-plane run and reject its first run. The
first run patched one live fragment microcode buffer between draws and produced
a torn sampled-alpha plane through row 514 while its vertex-alpha plane stopped
at row 306. The corrected run prepares four independently patched and locally
verified microcode copies before RSX rendering.

The corrected captures align over 385,785 union pixels through row 306. Sampled
texture alpha is 4..254, interpolated vertex alpha is 0..255, and their
quantized product has mean normalized alpha approximately 0.3152786. The
WP1019 pre-frame is byte-identical to WP1017's pre-frame.

WP1017's 5,346 changed pixels are a strict subset of this coverage. Expected
source alpha on that subset averages approximately 0.8837929, while the
observed green/blue change relative to the captured cloud RGB term corresponds
to only approximately 0.0058254. Therefore the one-level output is contradicted
by the measured fragment inputs; it is not explained by faint source art.

Do not change production shader or blend behavior yet. Measure runtime
`textureWeight`, opacity, exact final fragment alpha, and the exact production
`sky_fpo` RGB with blending disabled.

## Consequence

WP1020 will collect those final-output quantities in one release-disabled RPCS3
batch. The production late-depth repair remains unchanged.

RPCS3 remains implementation evidence only. No hardware package or hardware
test is requested, and single-player and TES3MP keep separate physical
start-to-visible-world gates over their shared engine implementation.

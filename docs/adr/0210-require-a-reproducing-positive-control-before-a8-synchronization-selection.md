# ADR 0210: Require a reproducing positive control before A8 synchronization selection

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1031
- Production behavior changed: no

## Context

WP1031 collected four independent runs of the exact WP1030 silent no-finish
EBOOT, content tree, stage, A8 surface, and automation. All four routes passed
and all four final frames contained zero high-chroma and zero saturated-primary
pixels.

The observed failure rate is therefore zero in four samples, but the one-sided
95% exact upper bound is approximately 52.7%. Earlier ordinary A8 controls
still contain 22,291 high-chroma pixels in WP1025 and 290 in WP1028.

## Decision

Do not credit the WP1030 finish variant and do not promote A8. Its matched
control did not reproduce the signature in four attempts, so the finish effect
remains unobservable.

WP1032 will repeat the exact WP1028 EBOOT and finish-disabled stage that most
recently produced the failure. Synchronization experiments require a currently
reproducing positive-control baseline before variants are compared.

## Consequence

The next work is a no-code, emulator-only reproducibility test. If the WP1028
positive control reproduces, its measured rate and severity can anchor a new
matched A/B. If it does not, the investigation must identify the environmental
or temporal variable before changing production rendering.

No hardware package or test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

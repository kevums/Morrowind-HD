# ADR 0209: Require repeated silent controls for intermittent A8 corruption

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1030
- Production behavior changed: no

## Context

WP1030 removed all cloud-boundary stdout and marker I/O from a same-EBOOT A8
finish A/B. The control omitted finish and the variant issued one finish before
the ordinary cloud draw. Both passed the exterior route and both final frames
contain zero high-chroma and zero saturated-primary pixels.

Earlier ordinary A8 controls produced 22,291 high-chroma pixels in WP1025 and
290 in WP1028. A single clean no-finish control therefore does not establish
that finish is effective; it establishes that the failure is intermittent.

## Decision

Do not promote finish or A8 from WP1030. The finish effect is not observable
because the matched silent control did not reproduce the failure.

WP1031 will repeat the exact WP1030 silent no-finish stage and EBOOT. A control
sample set must establish the failure frequency and severity distribution before
any synchronization variant is compared or selected.

## Consequence

Repeated sampling is slower but prevents a clean stochastic run from being
mistaken for a repair. No production behavior changes until a synchronization
operation beats a measured matched-control failure rate.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

# ADR 0207: Treat finish as a candidate until CPU instrumentation is matched

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-26
- Work package: WP-1028
- Production behavior changed: no

## Context

WP1028 used the exact WP1027 EBOOT and owner-content tree with the finish
sentinel absent. Both A8 runs passed the same exterior route with zero fatal or
Cell ENOMEM lines. The enabled frame has zero high-chroma and zero
saturated-primary pixels. The disabled frame has 290 high-chroma pixels and two
saturated-primary pixels in upper-band bounds `[64,107,926,126]`; 49 locations
overlap WP1025's high-chroma set.

The reduced severity compared with WP1025's 22,291 high-chroma pixels confirms
that the defect is timing-dependent. It also exposes one remaining A/B
confound: the finish-enabled branch prints a pre-draw record and writes a
post-draw marker, while the disabled branch does neither.

## Decision

Accept finish-before-first-A8-cloud as a causal candidate, not a certified
causal operation or production repair. Same-EBOOT evidence rules out link-image
drift, and the disabled control reproduces the failure category, but CPU logging
and file I/O are not matched closely enough for a timing-sensitive defect.

WP1029 will provide two sentinels that execute identical stdout and marker code.
The only branch difference will be the `rsxFinish` call itself.

## Consequence

If the equal-instrumentation control reproduces the high-chroma signature while
the finish variant remains clean, the barrier can advance to a production
candidate. Otherwise, neither A8 nor finish is promoted.

No hardware package or hardware test is requested. RPCS3 remains implementation
evidence only, and the separate single-player and TES3MP physical visible-world
gates remain open.

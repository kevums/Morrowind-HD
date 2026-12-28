# ADR 0146: Census native environment routes before lowering terrain blending

## Status

Accepted for WP967 on 2026-08-24.

## Context

WP966 routed OpenMW's explicit sky bin `-1` and terrain bins `0` and `1`
through the native RSX callback.  Its accepted RPCS3 frame removed the prior
pale-clear symptom, but visual inspection still showed severely stretched
shipwreck geometry and one intermittent yellow/orange upper band.  The route
marker only proved construction and callback entry; it did not prove that sky
or terrain leaves survived fail-closed extraction and RSX resource lowering.

OpenMW's terrain material enables `GL_BLEND` for every terrain pass, including
the first/base layer.  The PS3 extractor intentionally rejected all blending
because the backend did not yet preserve the exact OpenMW blend equation or the
blend-map texture on unit 1.  Enabling blending globally would therefore hide
the boundary instead of closing it.

## Decision

WP967 adds PS3-only environment provenance and an exact, diagnostic-only census:

- sky, terrain-base, and terrain-blend state sets receive distinct names;
- extraction records per-category leaf visits, rejection counts, emitted draws,
  and the last rejection reason;
- resource lowering records per-category visited and submitted draws;
- rejection reason `20` remains `BlendingEnabled`, while new reason `32` is
  `DiagnosticRouteSuppressed`;
- census stages may isolate sky or terrain with sentinel files, but builds
  without the census sentinel retain WP966's native sky and terrain routing;
- the formal gate uses exact route/census counts, ordinary controller-driven
  cabin-door travel, valid 1280x720 framebuffers, and zero fatal/allocation
  diagnostics.  Clear/fog color is not a gate because repeated controlled runs
  showed it is not a stable route discriminator.

WP967 does not enable native terrain blending.  The next renderer gate must
first isolate and lower the terrain base pass while blend layers remain
suppressed, then separately implement the unit-1 blend-map and exact
`SRC_ALPHA/ZERO` and `SRC_ALPHA/ONE` semantics.

## Evidence

The accepted formal result is
`reports/runtime/wp967-environment-census-rpcs3-0004` over:

- `wp967-environment-census-sky-only-rpcs3-0003`;
- `wp967-environment-census-terrain-only-rpcs3-0002`;
- `wp967-environment-census-combined-rpcs3-0001`.

All three retained the WP961 ordinary `A_Activate` route to exterior grid
`(16,4)`, eighteen post-transition world draws, valid framebuffers, and no
fatal, `std::bad_alloc`, or `ENOMEM` diagnostic.  The causal terrain and
combined runs each observed 16 base leaves and 33 blend leaves; every one was
rejected with reason 20, and zero terrain draws reached resource submission.
Sky routing was requested, but zero sky leaves reached this first-frame census,
so WP967 does not claim native sky geometry.

The stretched shipwreck silhouette remained with terrain diagnostically
suppressed and with terrain naturally rejected.  Terrain is therefore not the
source of that already-existing malformed geometry.  The WP966 yellow/orange
band was not reproduced in any accepted WP967 v2 framebuffer and remains an
intermittent open symptom.

An early v1 sky-only run is rejected because route labels did not causally
suppress the other category.  Later `-ReuseEvidence` verifier attempts
contaminated two v2 capture directories by copying RPCS3's current combined
frame; those directories are rejected.  The verifier now performs no runner or
guest-file mutation under `-ReuseEvidence`, and the accepted sky/terrain
captures were collected fresh afterward.

RPCS3 is implementation evidence only, never physical PS3 proof.  WP967 created
no hardware package and requested no hardware test.  Single-player physical
start-to-visible-world remains pending on WP955 v1.84, and TES3MP's physical
start-to-visible-world gate remains independently open over the shared engine.
No CECHA/B work is authorized by this decision.

## Consequences

The next work package has a smaller causal target: terrain-base extraction and
submission.  Blend-map lowering, stretched ordinary geometry, intermittent
banding, complete exterior rendering, performance, physical behavior, and both
physical visible-world gates remain open.

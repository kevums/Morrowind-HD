# ADR 0151: prove orthographic WorldLit main-display routing before correction

## Status

Accepted for WP-972.

## Context

WP-971 excluded corrupt ordinary indices, non-finite transforms, near-zero W,
truncated uploads, and mismatched RSX ranges. Its ordered trace contained 15
initial orthographic draws, seven perspective draws, and two repeated 53-draw
orthographic traversals after the ordinary cabin-door transition. Their active
RSX surface was unknown, so shadow-camera identity and cascade rendering were
inferences rather than direct evidence.

Production treats a finite `WorldLit` permutation as a normal world draw unless
it has already been selected as `ShadowAlpha`. It only enters the shadow frame
graph for `ShadowAlpha`, while historical cache-only capture code rewrote
orthographic `WorldLit` packets to shadow casters. Before changing production,
the actual selected program, cascade match, frame-graph state, backend pass
state, and bound RSX surface had to be observed together.

## Decision

Add an opt-in, release-disabled WP-972 trace without changing a render decision.
For the first 128 unique successfully submitted `(mesh, primitive-set,
traversal)` `WorldLit` draws, record projection classification, original and
selected finite program, a statistics-neutral exact-cascade lookup, resolved
shadow bindings and matrices, preparation result, resource emission, and native
submission.

Record every shadow admission, begin, end, and ensure operation while the
sentinel is active. At the backend, record shadow-pass begin/end state and the
actual surface last installed by `rsxSetSurface`. Surface classification must
match allocated color and depth backing memory; unallocated zero offsets cannot
identify a target. Independently bound the backend trace to 128 unique
geometry/projection pairs.

The diagnostic retains WP-971 geometry tracing, the accepted terrain base and
first blend-layer submissions, the ordinary controller door route, and the
independent framebuffer readback.

## Evidence and interpretation

Accepted RPCS3 evidence `wp972-camera-pass-surface-rpcs3-0003` contains 128
source records, 128 successful bridge records, and 128 RSX surface records. The
source and bridge records align exactly, and every one of 60 distinct source
geometry/projection pairs is covered by the RSX trace.

The bridge classifies 121 draws as orthographic and seven as perspective. All
128 remain `WorldLit`; none matches a published cascade, none contains a shadow
binding, and all prepare, emit, and submit successfully. No shadow frame-graph
or backend shadow-pass event occurs. All 128 backend records instead report
`main_display`, inactive shadow state, the two alternating display-buffer
offsets, the shared depth offset, and 1280x720 dimensions.

This disproves WP-971's possible cascade-surface interpretation. Production is
rendering the bounded orthographic `WorldLit` traffic as ordinary main-display
geometry, not as a shadow producer. The exact originating OSG camera object is
not named, and the trace alone does not prove that suppressing these draws will
repair the image.

The independently verified frame still contains detached and stretched
shipwreck/cabin wood and rock geometry across the Azura's Coast exterior. This
makes unmatched orthographic main-display submission a concrete causal
candidate, not yet a proven rendering root cause.

## Consequences

The next independently testable step is a release-disabled A/B guard that
suppresses only unmatched orthographic `WorldLit` main-display submissions while
retaining the seven perspective ordinary draws and accepted terrain paths. A
production shadow-caster rewrite remains premature because WP-972 finds no exact
cascade match or shadow binding.

RPCS3 is implementation evidence only. No WP-972 hardware package was created
or requested. WP-955 v1.84 remains the pending single-player physical image;
TES3MP's physical start-to-visible-world gate remains independently open over
the shared engine/display/input/content infrastructure and its additional
session/network layer.

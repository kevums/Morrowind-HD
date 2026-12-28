# ADR 0152: reject unmatched orthographic WorldLit suppression as a production fix

## Status

Accepted for WP-973.

## Context

WP-972 proved that 121 bounded orthographic `WorldLit` draws match no published
shadow cascade, contain no shadow binding, enter no shadow frame-graph or
backend pass, and reach the allocated 1280x720 main-display surface. The
post-door frame still contained detached and stretched shipwreck/cabin wood
and rock silhouettes, making those unmatched main-display submissions a
specific causal candidate.

That evidence did not justify a production rewrite or suppression. The exact
effect had to be measured while preserving the perspective player-camera path,
the accepted terrain-base and first terrain-blend submissions, ordinary
controller door travel, and the independent framebuffer readback.

## Decision

Add a release-disabled WP-973 guard. It applies only when the diagnostic
sentinel is present and only to a `WorldLit` draw with inactive shadow state,
an orthographic projection, no exact published-cascade match, and zero shadow
bindings. A matching draw is accepted without resource preparation, emission,
or RSX submission. Perspective `WorldLit` draws and every draw outside that
exact contract retain the production path.

Record the first 128 unique `(mesh, primitive-set, traversal)` decisions. The
trace must distinguish suppressed and retained decisions and include projection,
program, cascade, binding, preparation, emission, and submission state. Retain
the WP-971 source trace and WP-972 successful bridge/RSX traces so the surviving
path is independently visible. Outside both diagnostic sentinels, avoid the
statistics-neutral cascade lookup entirely.

Compare the accepted WP-972 and WP-973 frames by exact hash, RGB-pixel delta,
and a fixed dark-silhouette mask. The mask threshold is an RGB-component sum
below 320 and is locked only as an evidence comparison; it is not renderer
behavior or a quality metric.

## Evidence and interpretation

Accepted RPCS3 evidence `wp973-unmatched-orthographic-guard-rpcs3-0001`
contains exactly 128 guard decisions in the expected order: 15 suppressed
orthographic draws, seven retained perspective submissions, and 106 suppressed
orthographic draws. All 121 suppressed records have no cascade match or shadow
binding and show preparation, emission, and submission as zero. All seven
retained records prepare, emit, and submit.

The independent successful-submission traces subsequently fill with 128
perspective `WorldLit` source, bridge, and main-display RSX records and no
orthographic RSX record. No shadow frame-graph or backend event occurs. The
accepted terrain paths remain active with sixteen terrain-base and fifteen
first-layer terrain-blend submissions. Ordinary controller activation reaches
Azura's Coast (16,4), presents eighteen post-transition world draws, and
reports zero fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostics.

The guarded frame differs from WP-972, including 260,249 exact cream-to-gray
background pixels. It does not repair the detached geometry. Both frames have
the same 659,072-pixel dark-silhouette mask with zero differing mask pixels,
and visual inspection shows the same shipwreck/cabin wood and rock silhouettes
in the same positions. Clear and fog color have varied between earlier
controlled runs, so the background delta is recorded without treating one
color as correct.

WP-972's unmatched orthographic main-display candidate is therefore not the
cause of the detached ordinary geometry in this comparison. Diagnostic
suppression must not become production behavior. The surviving perspective
ordinary path and incomplete environment paths remain candidates, but WP-973
does not select a new root cause or claim correct exterior rendering.

## Consequences

Retain the release-disabled guard as a reproducible negative A/B and leave
production submission unchanged. The next independently testable product gap
is the incomplete environment: census the seventeen bridge-rejected
terrain-blend leaves and the one emitted but finite-mapper-rejected leaf before
adding another exact native permutation. Preserve the accepted base and first
blend-layer paths during that census.

RPCS3 is implementation evidence only. No WP-973 hardware package was created
or requested. WP-955 v1.84 remains the pending single-player physical image;
TES3MP's physical start-to-visible-world gate remains independently open over
the shared engine/display/input/content infrastructure and its additional
session/network layer.

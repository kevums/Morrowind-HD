# ADR 0161: Test post-door mixed-W causality

## Status

Accepted for WP-982.

## Context

WP-981 found sixteen post-door perspective ordinary WorldLit identities whose
referenced vertices straddle clip-space W. That census was observation-only;
it did not show whether those identities caused any part of the malformed
Azura's Coast frame. A bounded causal A/B was required before changing camera,
clipping, or production submission behavior.

## Decision

Add release-disabled sentinel `wp982-post-door-mixed-w-guard.enabled`. Preserve
the seven cabin identities, every first observation, every same-side exterior
identity, and all terrain/environment routes. Learn post-door candidates by the
same phase/mesh/primitive process-local key used for the corrected WP-981
census. Arm when the sixteenth unique exterior mixed-W candidate is known, then
suppress repeats of only the learned candidates before native backend
submission.

Do not use a total-identity threshold. Traversal exposed 59, 60, 61, or 62
unique identities across diagnostic iterations. The stable fact is the exact
sixteen-shape mixed-W set, not the total number discovered before a particular
frame.

Delay the independent WP-961 door readback until an armed marker exists. Emit
that marker only after the candidate count is sixteen and at least one repeat
has actually been suppressed. This prevents discovery frames or pre-arm frames
from being mistaken for the causal result.

Reject the guard as a production repair regardless of whether it changes the
frame: dropping camera-plane-straddling geometry is diagnostic intervention,
not clipping.

## Evidence

Accepted RPCS3 evidence
`reports/runtime/wp982-post-door-mixed-w-guard-rpcs3-0005` completes the
ordinary DualShock 3 `A_Activate` route from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`. It learns sixteen candidates, arms at unique record 30
(exterior record 23), suppresses eleven repeats, and only then captures the
1280×720 door-transition frame. The route retains eighteen post-transition
world draws and reports no fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The seven cabin shape signatures and all sixteen candidate shape/projection
signatures match WP-981 exactly. Fifteen candidates also match the complete
referenced positive/negative-W counts. The remaining 227-vertex shape changes
from 734/472 to 722/484 with camera timing but remains unambiguously mixed; no
candidate has near-zero W.

The A/B changes 327,880 pixels, including 286,588 pixels in the world region.
Visual inspection shows that the long detached wooden scaffold and shipwreck
silhouettes disappear. The large rock mass, black lower terrain, cream
clear/fog region, and an incoherent exterior remain. The mixed-W set is thus a
causal contributor to the wooden silhouettes, but it is neither the root cause
nor a repair.

The captured generic WP-961 wrapper records `passed=false` solely because its
old parser required the readback-config line to end after `enabled=1`; the
guest correctly emitted the new `wait_for_wp982=1` field. Every substantive
WP-961 route/readback predicate passes. The WP-982 formal verifier records this
boundary, and the runner parser is corrected for future captures. The evidence
itself is not replayed or rewritten.

The linked ELF retains PS3 OSABI `0x66` and the canonical 640-import table.

## Consequences

Do not ship or enable the WP-982 suppression guard. WP-983 will return to an
observation-only route, retain all perspective ordinary WorldLit submissions,
and map the surviving rock/terrain groups by clip side, NDC/screen coverage,
depth, texture, and render-bin evidence before selecting another causal A/B.

This decision does not prove correct exterior rendering, physical PS3
operation, or TES3MP hardware operation. No WP-982 hardware package or
hardware-test request exists. WP-955 v1.84 remains the pending single-player
physical image, and the TES3MP physical start-to-visible-world gate remains
separately open over the shared engine plus its additional session/network
layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

# ADR 0158: Census environment camera transforms

## Status

Accepted for WP-979.

## Context

WP-978 submitted all sixteen terrain-base leaves and all thirty-three
encountered terrain-blend leaves, but the detached exterior silhouette did not
change materially. Terrain rejection was therefore no longer a useful repair
hypothesis. The next independently testable boundary was the camera and
transform state of the terrain draws that actually reach the backend.

## Decision

Add release-disabled sentinel
`wp979-environment-transform-census.enabled`. After a successful backend
submission, record each unique environment draw's local, view, clip, and NDC
bounds, first transformed vertex, complete model-view, projection, and MVP bit
patterns, W-sign counts, clip counts, route, and hashes. Bound the census at 256
unique keys and create no diagnostic draw or shader submission.

## Evidence

Accepted RPCS3 evidence
`reports/runtime/wp979-environment-transform-census-rpcs3-0003` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin”
to Azura's Coast `(16,4)` and retains eighteen post-transition world draws.
There are no fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostics.

The exact 104-record census contains two orthographic groups. Each contains
sixteen terrain-base and thirty-three terrain-blend records, for 98
orthographic records total. A third, perspective group contains six
terrain-base records and no blend record. All 159,744 referenced vertices have
finite clip coordinates; 158,362 have positive W, 1,382 have negative W, none
have near-zero W, and 152,548 are inside the clip volume.

The perspective projection exactly equals the retained main-perspective
projection recorded by WP-971. The two orthographic projections exactly equal
the two post-door orthographic WorldLit projection groups recorded by WP-971.
The census does not record camera object identity, so this evidence does not
identify either orthographic group as a shadow camera.

The linked ELF retains PS3 OSABI `0x66` and the canonical 640-import table. The
independent frame differs from WP-978 by 1,317 pixels at maximum channel delta
one and retains the same 659,072-pixel dark mask. The exterior remains
malformed.

## Consequences

WP-980 may now make one bounded causal change: suppress only orthographic
TerrainBase and TerrainBlend submissions before the main-display backend while
retaining all perspective environment draws and ordinary WorldLit draws. The
expected census boundary is 98 suppressions and six perspective terrain
retentions. A changed or unchanged independent frame will accept or reject
that candidate.

This decision does not prove the unmatched orthographic passes cause the
malformed exterior, correct rendering, physical PS3 operation, or TES3MP
hardware operation. No WP-979 hardware package or hardware-test request
exists. WP-955 v1.84 remains the pending single-player physical image, and the
TES3MP physical start-to-visible-world gate remains separately open over the
shared engine plus its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

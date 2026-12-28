# ADR 0156: Census the final terrain-blend ordinals

## Status

Accepted for WP-977.

## Context

WP-976 submits terrain-blend layer ordinals one and two on the ordinary
owner-only cabin-door route. Thirty-one of thirty-three blend leaves reach the
exact native TerrainBlend contract; two leaves remain rejected at the OSG
bridge. Aggregate counts cannot decide whether those leaves are two
ordinal-three passes or ordinal three plus ordinal four in one terrain chunk.

Selecting all deeper layers would erase that distinction and would turn an
unknown selection boundary into behavior.

## Decision

Add a release-disabled sentinel,
`wp977-terrain-blend-deep-census.enabled`, that labels ordinal-three and
ordinal-four terrain state sets without selecting either for submission. Extend
the bridge's terrain provenance recognition to those two fixed names, retain
the normal blending rejection, and record at most four unique semantic keys.

Each record contains the blend-layer ordinal, captured shader hash and mapping,
mesh identity, diffuse texture identity and dimensions, blend-map identity and
dimensions, active texture units, and `submitted=0`. The runner copies the
durable census file into the evidence directory. The normal WP-970 aggregate
resource path remains authoritative for accepted draws.

## Evidence

Accepted evidence
`reports/runtime/wp977-terrain-blend-deep-census-rpcs3-0001` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`, retains eighteen post-transition world draws, and has no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The formal verifier proves:

- exactly two unique rejection records exist and both are layer ordinal three;
- no ordinal-four record exists on this route;
- the records use two distinct meshes, one shared 256x256 diffuse texture, and
  two distinct 10x10 blend maps;
- both use the already mapped `writeNormals=1` hash
  `8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7`;
- diagnostic submissions remain zero, while accepted counts remain thirty-one
  blend and sixteen base draws;
- the linked ELF has PS3 OSABI `0x66` and the canonical 640-import table; and
- the independent frame differs from WP-976 by only 1,854 pixels with maximum
  channel delta one and an identical thresholded dark-region mask.

## Consequences

WP-978 may expose only layer ordinal three to the reviewed native contract. Its
first gate must preserve sixteen base submissions, reduce bridge rejections
from two to zero, increase exact blend submissions from thirty-one to
thirty-three, retain zero mapper and runtime failures, verify an independent
frame, and add no ordinal-four selection.

Completing terrain-layer submission will not by itself prove correct scenery.
If WP-978 retains the detached silhouette, the next audit gap returns to the
ordinary perspective camera/transform and environment path rather than adding
more terrain shader behavior.

This does not prove physical PS3 rendering or TES3MP hardware operation. No
WP-977 hardware package or hardware-test request exists. WP-955 v1.84 remains
the pending single-player physical image, and the TES3MP physical
start-to-visible-world gate remains separately open over the shared engine plus
its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

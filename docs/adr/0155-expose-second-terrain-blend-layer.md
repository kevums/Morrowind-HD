# ADR 0155: Expose the second terrain-blend layer

## Status

Accepted for WP-976.

## Context

WP-975 maps all sixteen final terrain-blend passes to the reviewed native
color contract but leaves seventeen later-layer draws rejected at the OSG
bridge. The WP-974 census proves fifteen terrain chunks have more than one
blend pass. It also proves that the seventeen rejected draws consist of fifteen
final `writeNormals=1` passes and two intermediate passes. Therefore exactly
fifteen draws occupy blend-layer ordinal two and exactly two draws are deeper.

The census does not determine whether those two deeper draws are both ordinal
three or are ordinals three and four in one chunk. Exposing every remaining
draw would erase that independent boundary.

## Decision

Add a release-disabled sentinel,
`wp976-terrain-blend-second-layer.enabled`, to the cumulative PS3 terrain
material overlay. When present, the state set for `layers.begin() + 2` uses the
already reviewed `OpenMWPS3TerrainBlendContractEnvironment` contract. The first
blend layer remains selected by WP-970. Layers deeper than ordinal two retain
the ordinary environment name and fail closed at the OSG bridge.

The implementation is an incremental overlay applied after the cumulative
WP-970 overlay. It changes only PSL1GHT behavior and reports both a material
configuration marker and a native aggregate marker. The exact blend, depth,
texture, matrix, material, and finite shader contracts remain unchanged.

## Evidence

Accepted evidence
`reports/runtime/wp976-terrain-blend-second-layer-rpcs3-0001` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`, retains eighteen post-transition world draws, and has no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The formal verifier proves:

- exactly blend-layer ordinals one and two are selected while deeper layers
  remain fail-closed;
- terrain-blend bridge rejections fall from seventeen to two and exact resource
  and RSX submissions rise from sixteen to thirty-one;
- mapper rejections remain zero and sixteen base submissions are unchanged;
- the linked ELF has PS3 OSABI `0x66` and the canonical 640-import table; and
- the independently verified 1280x720 frame differs from WP-975 by 590,244
  pixels with maximum channel delta 39, while its thresholded dark-region mask
  is identical.

Visual inspection confirms that the new blend layer changes surface color but
does not repair the detached shipwreck/cabin geometry or black lower terrain.

## Consequences

WP-977 will census the exact layer ordinal, program hash, and semantic identity
of the two remaining bridge rejections without changing submission behavior.
It must preserve two bridge rejections, zero mapper rejections, thirty-one blend
submissions, sixteen base submissions, and the same ordinary door route.

This does not prove correct exterior scenery, physical PS3 rendering, or
TES3MP hardware operation. No WP-976 hardware package or hardware-test request
exists. WP-955 v1.84 remains the pending single-player physical image, and the
TES3MP physical start-to-visible-world gate remains separately open over the
shared engine plus its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

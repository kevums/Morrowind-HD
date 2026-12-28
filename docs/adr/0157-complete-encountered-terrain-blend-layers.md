# ADR 0157: Complete the encountered terrain-blend layers

## Status

Accepted for WP-978.

## Context

WP-977 proved that the final two fail-closed terrain-blend leaves on the
ordinary owner-only cabin-door route are both layer ordinal three. They use
the already mapped `writeNormals=1` color-equivalent TerrainBlend program. No
ordinal-four draw was observed.

This made ordinal three an exact, independently testable selection boundary.
It did not justify enabling an ordinal-four path or claiming the malformed
exterior was caused by terrain rejection.

## Decision

Add release-disabled sentinel
`wp978-terrain-blend-third-layer.enabled`. When enabled, only layer ordinal
three receives `OpenMWPS3TerrainBlendContractEnvironment`; ordinals one and
two retain their accepted routes and ordinal four remains unselected. Publish
an aggregate marker with exact bridge, mapper, resource, and base counts.

## Evidence

Accepted RPCS3 evidence
`reports/runtime/wp978-terrain-blend-third-layer-rpcs3-0001` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin”
to Azura's Coast `(16,4)` and retains eighteen post-transition world draws.
There are no fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostics.

The formal verifier proves that all sixteen terrain-base leaves and all
thirty-three encountered terrain-blend leaves reach the exact resource and RSX
path. Bridge rejection, finite-mapper rejection, and last-resource failure are
zero. Ordinal four is not selected. The linked ELF retains PS3 OSABI `0x66`
and the canonical 640-import table.

The independent frame differs from WP-977 by 3,093 pixels with maximum channel
delta one and an identical 659,072-pixel dark mask. Visual inspection still
shows detached and stretched shipwreck/cabin wood and rock geometry over cream
sky and black lower terrain.

## Consequences

The terrain-layer rejection gap is closed for every terrain draw encountered
on this route. It is causally disproved as the repair for the detached
silhouette. This does not prove correct exterior rendering.

WP-979 returns to the retained ordinary perspective camera/transform and
environment path with an observation-only census. It must preserve the exact
sixteen base and thirty-three blend submissions while recording bounded local,
model-view, projection, bounds, and clip-space evidence for retained
perspective ordinary draws.

This does not prove physical PS3 rendering or TES3MP hardware operation. No
WP-978 hardware package or hardware-test request exists. WP-955 v1.84 remains
the pending single-player physical image, and the TES3MP physical
start-to-visible-world gate remains separately open over the shared engine plus
its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

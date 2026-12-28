# ADR 0154: Map the terrain-blend writeNormals color path

## Status

Accepted for WP-975.

## Context

WP-974 captured every remaining terrain-blend rejection on the ordinary
owner-only cabin-door route. Fifteen bridge records and the sole finite-mapper
record used shader hash
`8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7`.
All sixteen records shared the exact diffuse texture, blend map, material,
additive blend, depth, and texture-matrix contract already mapped by WP-970.
The other two bridge records already used the WP-970 program hash. WP-974 did
not submit any rejected draw.

Static source review identifies the unknown permutation as the final terrain
layer. `components/terrain/material.cpp` defines `writeNormals=1` only when the
layer iterator equals `layers.end() - 1`. In the compatibility terrain fragment
shader, that define adds only a `gl_FragData[1]` view-normal write; the main
color path remains `gl_FragData[0]`. The native PS3 TerrainBlend path exposes
and consumes only main color, not a normal MRT.

## Decision

Add only the captured hash as alias `terrain_blend_write_normals` for the
existing finite `TerrainBlend` native program. Do not change the OSG bridge
selection boundary: all seventeen later-layer leaves remain rejected.

Add a release-disabled marker sentinel,
`wp975-terrain-blend-write-normals.enabled`, to report the exact alias and
aggregate routing result. The sentinel controls evidence output, not the exact
hash mapping. Unknown hashes remain fail-closed, and the native path does not
claim to publish the compatibility shader's normal MRT.

## Evidence

Accepted evidence
`reports/runtime/wp975-terrain-blend-write-normals-rpcs3-0001` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`, retains eighteen post-transition world draws, and has no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The formal verifier proves:

- the exact captured hash maps to `TerrainBlend` with `writeNormals=1`, main
  color equivalence, and no native normal MRT;
- all seventeen bridge rejections remain, finite-mapper rejections fall from
  one to zero, and terrain-blend submissions rise from fifteen to sixteen;
- sixteen terrain-base submissions remain unchanged;
- the linked ELF has PS3 OSABI `0x66` and the canonical 640-import table; and
- the independently verified 1280x720 frame contains world-region pixels but
  differs from WP-974 by only 438 pixels, each with maximum channel delta one,
  while its thresholded dark-region mask is identical.

The last comparison is negative visual evidence. The malformed detached
shipwreck/cabin scenery and black lower terrain remain; the alias does not fix
the exterior.

## Consequences

WP-976 may expose only terrain-blend layer ordinal two to the same exact native
contract. The WP-974 census proves fifteen chunks have such a layer; two
deeper-ordinal draws remain. Its first gate must retain sixteen base
submissions, reduce bridge rejections from seventeen to two, increase exact
blend submissions from sixteen to thirty-one, retain zero mapper and runtime
failures, and keep deeper layers fail-closed.

This does not prove correct exterior scenery, physical PS3 rendering, or
TES3MP hardware operation. No WP-975 hardware package or hardware-test request
exists. WP-955 v1.84 remains the pending single-player physical image, and the
TES3MP physical start-to-visible-world gate remains separately open over the
shared engine plus its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

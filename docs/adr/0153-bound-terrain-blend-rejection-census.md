# ADR 0153: Bound the remaining terrain-blend rejection census

## Status

Accepted for WP-974.

## Context

WP-970 submits sixteen terrain-base leaves and fifteen first-layer terrain-blend
draws on the owner-only cabin-door route. Seventeen terrain-blend leaves still
fail closed at the OSG bridge because their state set is not the selected
first-layer contract, and one selected leaf reaches the finite shader mapper but
has an unknown program hash. Extending the mapper from aggregate counters would
have assumed that these leaves shared the reviewed texture, material, blend,
depth, and matrix contract.

WP-973 was a negative causal A/B and is not production behavior. Its
orthographic guard is absent from this work package.

## Decision

Add a release-disabled sentinel,
`wp974-terrain-blend-rejection-census.enabled`, that observes both rejection
boundaries without changing their decisions.

The bridge resolves the captured-compatibility program hash in a diagnostic-only
cache and records at most 64 unique semantic keys. The native resource sink
independently records finite-mapper rejections. A semantic key contains mesh,
diffuse texture, blend-map texture, and program hash; traversal number remains
evidence but is not a key because repeated camera passes renumber the same
terrain leaves. The first bridge record truncates the diagnostic file for each
process, and later records append.

Each record includes the combined shader hash and mapping result, texture-unit
roles and dimensions, blend and depth state, exact material float bits, and both
4x4 texture matrices. Every record states `submitted=0`. The normal WP-970
resource and RSX paths remain authoritative for accepted submissions.

## Evidence

Accepted evidence
`reports/runtime/wp974-terrain-blend-rejection-census-rpcs3-0002` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin” to
Azura's Coast `(16,4)`, retains eighteen post-transition world draws, and has no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The formal verifier proves:

- exactly seventeen unique bridge rejections and one unique mapper rejection;
- zero diagnostic submissions;
- sixteen terrain-base and fifteen terrain-blend submissions remain accepted;
- all eighteen census records use diffuse unit 0 at 256x256, blend-map unit 1
  at 10x10, `SRC_ALPHA/ONE`, depth `EQUAL` with writes enabled, one exact
  material state, and identical exact diffuse and blend texture matrices;
- fifteen bridge records and the sole mapper record use unknown hash
  `8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7`;
  two bridge records already use the WP-970 mapped hash; and
- the linked ELF has PS3 OSABI `0x66` and the canonical 640-import table.

The first attempted trace counted repeated traversal numbers as distinct and
produced 43/2 records. It was rejected, the key was corrected to semantic draw
identity, and only the 17/1 rerun is accepted.

## Consequences

WP-975 may map only hash
`8caace95e5f68298bbaab6a888ac227d238a663164bc0f3f07d937fb652932b7`
to the existing exact `TerrainBlend` native contract. Its independent gate must
keep all seventeen bridge rejections, eliminate the one mapper rejection, and
increase exact terrain-blend submissions from fifteen to sixteen. The fifteen
same-hash bridge records remain outside that gate until their layer-selection
boundary is independently reviewed.

This does not prove correct exterior scenery, physical PS3 rendering, or
TES3MP hardware operation. No WP-974 hardware package or hardware-test request
exists. WP-955 v1.84 remains the pending single-player physical image, and the
TES3MP physical start-to-visible-world gate remains separately open over the
shared engine plus its additional session/network layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

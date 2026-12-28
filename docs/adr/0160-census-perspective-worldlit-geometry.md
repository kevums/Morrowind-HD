# ADR 0160: Census perspective WorldLit geometry

## Status

Accepted for WP-981.

## Context

WP-980 removed every encountered orthographic terrain submission without
materially changing the malformed post-door frame. WP-971's broader
ordinary-geometry trace reached its 128-record ceiling before it could observe
the exterior perspective ordinary WorldLit set. A dedicated observation was
needed before selecting another causal renderer change.

## Decision

Add release-disabled sentinel
`wp981-perspective-worldlit-census.enabled`. After a successful backend
submission, record only perspective WorldLit packets on the ordinary
environment route. Capture geometry and index bounds, object/view/clip/NDC
bounds, full matrices, and texture, material, raster, light, shadow, ambient,
and fog state. Do not issue a diagnostic draw and do not change rendering.

Classify the seven shapes already established by WP-971 as the initial cabin.
The first new mesh and primitive pair after those seven begins the post-door
namespace. Deduplicate by phase plus mesh and primitive identity. Do not use
process-local pointers or native handles as cross-run content identity; compare
stable shape, byte, index, and object-bound signatures instead.

Reject the first WP-981 iteration because its uniqueness key included traversal
order. Traversal changes across frames, so repeated geometry filled the
256-record ceiling. Adopt the corrected phase/mesh/primitive key.

## Evidence

Accepted RPCS3 evidence
`reports/runtime/wp981-perspective-worldlit-census-rpcs3-0002` completes the
ordinary DualShock 3 `A_Activate` transition from “Unknown Shipwreck, Cabin”
to Azura's Coast `(16,4)` with eighteen post-transition world draws and no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic.

The trace contains exactly sixty unique successful perspective ordinary
WorldLit records: seven cabin and fifty-three exterior. The seven cabin shapes
match WP-971 exactly under stable geometry signatures. All 40,203 referenced
clip results are finite, all index bounds are valid, and none has near-zero W.
Twenty records contain both positive and negative W: four cabin and sixteen
exterior. Exterior record 23 reaches an absolute NDC magnitude of
2,223.591796875.

The linked ELF retains PS3 OSABI `0x66` and the canonical 640-import table. The
independent frame differs from WP-979 by 3,439 pixels at maximum channel delta
one, retains exactly 659,072 dark pixels, and changes zero pixels in the dark
mask. Visual inspection still shows detached and stretched shipwreck, coast,
and rock geometry over cream sky and black lower terrain.

## Consequences

WP-981 proves neither that mixed-W draws cause the malformed frame nor that the
renderer is repaired. It provides a bounded next A/B: WP-982 will suppress only
the sixteen post-door perspective ordinary WorldLit identities that straddle
clip-space W, while retaining the cabin, same-side exterior ordinary geometry,
and every terrain/environment submission.

This decision does not prove correct exterior rendering, physical PS3
operation, or TES3MP hardware operation. No WP-981 hardware package or
hardware-test request exists. WP-955 v1.84 remains the pending single-player
physical image, and the TES3MP physical start-to-visible-world gate remains
separately open over the shared engine plus its additional session/network
layer.

RPCS3 is implementation evidence only and is not physical PS3 proof.

# ADR 0163: Prove the native WorldLit matrix convention

## Context

WP-982 proved that post-door mixed-W ordinary geometry contributes the long
detached wooden silhouettes but is not the entire exterior fault. WP-983 then
rejected the remaining all-negative-W identity as a justified repair target.
The next unresolved boundary was the matrix convention shared by every
ordinary draw: OSG composes row vectors, while the finite Cg shaders consume
column vectors.

A static reading found a consistent chain. `copyMatrix` transposes OSG model
view and projection matrices, the backend multiplies `projection * modelView`,
`world_lit_branch_free_primary.vcg` evaluates
`mul(modelViewProjection, position)`, and PSL1GHT uploads four matrix rows
without an additional transpose. Static consistency was not accepted as proof
of what the native rasterizer consumed.

## Decision

Add the release-disabled
`/app_home/openmw/wp984-matrix-convention-anchor.enabled` diagnostic. Submit
every qualifying source draw normally. Immediately afterward, submit a known
three-vertex triangle through the same production `world_lit` vertex program
and its reflected `modelViewProjection` constant, paired with the no-input
constant-magenta fragment program. Disable depth and culling only for the
additive anchor.

Use asymmetric model-view and projection matrices chosen so the four plausible
interpretations occupy disjoint screen regions:

- `projection * modelView`: upper center;
- `modelView * projection`: lower left;
- `transpose(projection * modelView)`: lower right;
- `transpose(modelView * projection)`: upper right.

Record CPU input matrices, the CPU product, predicted clip/NDC points, native
shader reflection, and the exact four constant rows passed to RSX. Require a
machine verifier to reproduce all four screen triangles and classify the exact
magenta pixels. The diagnostic must not suppress or replace source geometry,
must remain disabled in release, and must not produce a hardware package.

## Evidence

`reports/runtime/wp984-matrix-convention-anchor-rpcs3-0001` completed the
ordinary cabin-door route to Azura's Coast `(16,4)`, the retained two-cycle POV
route, and the independent post-transition readback with zero fatal or
allocation diagnostics.

The CPU `anchor_mvp` and native `rsx_mvp_upload` are bit-identical across all
16 words. Reflection reports position attribute 0, MVP constant index 0, float4x4
type 11, four rows, and program constant start 0. The 1280 by 720 frame contains
12,945 exact magenta pixels at `x=422..727`, `y=174..284`. Coverage is 100% for
the predicted `projection * modelView` triangle and 0% for each alternative.

The frame still contains the source scene because the anchor is additive. It
retains recognizable but detached/stretched shipwreck and rock geometry plus
the largely black lower terrain region. Correct matrix convention therefore
does not imply correct exterior rendering.

## Consequences and boundary

The ordinary OSG-to-Cg transpose, backend multiplication order, reflected
constant location, raw four-row upload, and native raster interpretation agree.
Do not change production matrices to pursue this symptom. Simple transpose,
row/column-major, and `M*P` versus `P*M` theories are rejected for this path.

WP-985 should map surviving source identities to raster pixels with the
production WorldLit position path and compare native pixel bounds to CPU clip
and screen bounds before another causal A/B.

This is RPCS3 implementation evidence, not physical PS3 proof. Single-player
and TES3MP physical start-to-visible-world remain separate open gates over the
shared engine/RSX/input/display/content infrastructure. TES3MP retains its
additional session/network layer. No WP-984 hardware package or request is
created, and CECHA/B remains deferred.

# ADR 0167: Attribute the dominant shape to the owner shipwreck merge

- Status: accepted static owner-content attribution
- Date: 2026-08-25
- Work package: WP-988
- Production behavior changed: no

## Context

WP986 mapped the native WorldLit shape `(3004 vertices, 2509 triangles)` to
the detached shipwreck-like screen region. WP987 showed that omitting only
that topology removes most of the corresponding rail/hull-like geometry, but
the timing-confounded captures did not identify a semantic asset or prove a
transform defect. Permanent suppression remained invalid.

The next question is static: determine which owner NIF produces the packet and
whether OpenMW or the PS3 bridge omits a nested NIF transform. A new emulator
or hardware run cannot answer that more directly than the source asset and
the optimizer contract.

## Decision

Extend the host-only NIF exporter to schema 2 with additive block, traversal,
shape-local, ancestor-chain, and composed-global transform metadata. Preserve
the existing transformed vertex export. Extract only the user's local
`Morrowind.bsa`, export candidate shipwreck assets with the pinned Nifly
checkout, and keep all owner payloads in ignored cache paths.

No single raw NIF shape has the target topology. Instead, exactly 19
renderable shapes in `meshes/x/ex_de_shipwreck.nif` share
`Tx_wood_wethered.tga` and the same exported render state. Their counts sum to
exactly 3,004 vertices and 2,509 triangles. The members are the exterior
railings, trapdoor base, ten ribs, bottom railing, new-cabin section, and mast.
This is the exact source group that OpenMW's geometry optimizer can merge.

Audit every member's complete transform chain. Each member is nested below an
identity `Ex_DE_shipwreck` root and a distinct nonidentity parent, and also has
a nonidentity shape-local transform. Independently composing root, parent, and
shape-local transforms reproduces all 19 exported global transforms.

OpenMW creates matrix-transform nodes from NIF transforms, then runs
`FLATTEN_STATIC_TRANSFORMS`, `REMOVE_REDUNDANT_NODES`, and `MERGE_GEOMETRY` in
that order. Flattening applies the accumulated matrix directly to drawable
attributes; merging offsets indices into the combined arrays. The PS3 bridge
then captures the RenderLeaf projection/model-view and copies the already
optimized positions into native vertices. Applying the NIF chain again in the
PS3 bridge would double-transform valid geometry.

## Evidence and boundary

The owner BSA hash is
`3dcd5e6bfa08245521a53374bf733ee5c920df49103898a15aa31144ad64cf48`.
The target NIF hash is
`6a513c6c14b3e6be472d52d1710edefee48edf891be999d75875a02cf06cd7bc`.
No owner vertices, textures, BSA data, or NIF payload are committed.

The formal verifier passes all ten gates for owner hashes, schema/source,
exact membership, compatible state/arrays, independent transform composition,
transformed bounds, OpenMW/PS3 source semantics, WP986 identity, WP987 variant
identity, and the three-run matrix/clip cross-check. WP986 and both final
WP987 runs agree on 7,527 indices, projection hash `11a107ac15cb05cb`,
model-view hash `2b985e08d57da549`, 3,984 positive-`w` indices, 3,543
negative-`w` indices, and no near-zero `w`.

This proves the semantic source as the 19-shape weathered-wood merge from
`ex_de_shipwreck.nif`; it does not prove that the exterior instance placement,
door destination, camera/view transform, or PS3 matrix interpretation is
correct. The exterior remains malformed. Valid shipwreck geometry is neither
deleted nor changed.

No new RPCS3 run, Cell image, hardware package, or physical test request is
created. RPCS3 remains implementation evidence only. Single-player and TES3MP
retain separate physical start-to-visible-world gates over their shared
engine infrastructure.

## Consequence

WP989 should compare the owner ESM door destination and exterior shipwreck
reference transforms with an exact runtime target model-view, optimized bounds,
and clip-space trace. It must distinguish content placement, camera placement,
and matrix handling before adopting a production fix. Hardware is not needed
for that gate.

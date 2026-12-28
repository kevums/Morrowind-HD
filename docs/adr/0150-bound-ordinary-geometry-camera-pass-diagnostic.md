# ADR 0150: bound ordinary geometry at the camera-pass and RSX boundary

## Status

Accepted for WP-971.

## Context

WP-970 submitted the first exact two-texture terrain blend layer, but the
ordinary cabin-door exterior framebuffer still contained malformed or stretched
geometry. A valid native draw counter alone could not distinguish corrupt source
indices, non-finite transforms, an invalid perspective divide, a truncated RSX
upload, a mismatched draw range, or a valid draw submitted during the wrong OSG
camera pass.

The named native world bin is visited by both the player camera and OpenMW's
orthographic shadow cameras. Earlier cache-only capture work deliberately
preferred perspective traversals and rewrote retained orthographic `WorldLit`
packets as `ShadowAlpha` producers. Production submission must not silently
assume that every finite `WorldLit` permutation belongs to the player camera.

## Decision

Add an opt-in, release-disabled diagnostic bounded to 128 unique
`(mesh, primitive, traversal)` ordinary draws. After a successful native
submission it records:

- source vertex and index counts and exact index bounds;
- object, clip, and normalized-device-coordinate bounds;
- finite and perspective-W censuses;
- the complete projection, model-view, and composed MVP bit patterns; and
- the native geometry handle and submitted state.

At the RSX `WorldLit` boundary, independently record up to 128 unique geometry
handles with local-memory offsets, packed byte count, attribute stride and
offsets, index type, and actual draw range. Enable both sides only when
`wp971-ordinary-geometry-boundary.enabled` is present.

The bridge continues to transpose OSG row-vector matrices once into the
row-major scalar arrays consumed by `rsxSetVertexProgramParameter`; the verifier
therefore evaluates the same `projection * modelView` and `mul(M, v)` convention
used by the Cg vertex program.

The diagnostic SELF must use the canonical PS3 pipeline: default `ppu-strip`,
then `sprxlinker`, then `make_self_npdrm`. A verifier now rejects an ELF unless
OSABI is `0x66`, every `.lib.stub` import count is nonzero, and the summed import
counts exactly cover `.rodata.sceFNID` and `.data.sceFStub`. This prevents the
pre-main invalid-instruction failure reproduced by the first discarded WP-971
images.

## Evidence and interpretation

Accepted RPCS3 evidence `wp971-ordinary-geometry-boundary-rpcs3-0006` contains
128 ordinary records, 64,962 referenced indices, and 53 unique geometry handles.
Every index is in range, every clip result is finite, no perspective W is near
zero, and each unique source geometry matches an RSX upload and draw range.

The ordered trace contains four exact projection groups:

- 15 initial orthographic cabin draws;
- 7 initial perspective player-camera draws;
- 53 post-door orthographic draws; and
- a second 53-draw post-door orthographic traversal with identical geometry and
  a fixed traversal-number delta.

The door press occurs after record 22 and before record 23. The two later groups
therefore belong to the controller-driven exterior transition. Their adjacency,
orthographic matrices, exact repeated geometry, and the active two-cascade
Balanced profile make shadow-camera identity a well-supported inference, but
WP-971 did not log the active RSX surface. It proves that orthographic
`WorldLit` draws reach RSX submission; it does not yet prove whether those draws
land on the main surface, a cascade surface, or both.

The independently verified 1280x720 post-transition frame remains malformed.
WP-971 does not claim correct exterior scenery or establish a rendering root
cause.

## Consequences

Source geometry corruption, out-of-range indices, non-finite clip transforms,
near-zero W, truncated native uploads, and mismatched draw ranges are no longer
the leading explanation for this capture. The next independently testable gate
is to record camera classification, selected finite program, frame-graph cascade
state, and active RSX surface around every orthographic ordinary draw. Only then
may production recast an opaque orthographic `WorldLit` draw as a shadow caster,
route it to its exact cascade, or suppress it if the pass cannot be matched.

RPCS3 is implementation evidence only. No WP-971 hardware package was created
or requested. WP-955 v1.84 remains the pending single-player physical image;
the TES3MP physical start-to-visible-world gate remains independently open over
the same shared engine infrastructure and its extra session/network layer.

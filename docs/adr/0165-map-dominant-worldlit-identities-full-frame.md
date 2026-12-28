# ADR 0165: Map dominant WorldLit identities with a batched full-frame overlay

- Status: accepted RPCS3 diagnostic evidence
- Date: 2026-08-25
- Work package: WP-986
- Supersedes no production behavior

## Context

WP-985 proved that 51 current perspective WorldLit source identities reach the
native raster through their production geometry, indices, MVP, and vertex
program. It ranked exact native contributions but placed each identity in a
small isolated tile. Atlas coverage alone did not show which contributors
formed the detached shipwreck-like geometry, giant right-side solids, or black
lower region in the ordinary malformed exterior.

The next diagnostic must map several high contributors in one RPCS3 route. It
must retain ordinary source drawing, avoid semantic names derived from pointer
values, and preserve the physical-evidence boundary.

## Decision

Add the release-disabled
`/app_home/openmw/wp986-identity-overlay.enabled` diagnostic. Reuse WP-985's
complete post-camera source cache, but select the eight highest accepted
contributors by stable geometry shape: vertex count, triangle count, and
occurrence for repeated shapes. Sequence, traversal, pointers, and native
resource handles remain observations only.

After all ordinary sources are submitted, copy the eight selected packets and
re-submit their exact production geometry, indices, MVP, viewport, scissor,
depth-test enable, and culling state with the production `world_lit` vertex
program. Use one of eight prepatched constant-color fragment microcode copies.
Disable depth writes, blending, and alpha test only for the label copies. Use
`LEQUAL` against the depth already written by the source so its own equal-depth
surface can be colored while nearer ordinary geometry still occludes it.

Trace CPU identity and native reflection/submission records end to end. Replay
complete epoch-tagged overlays until the WP-961 door readback marker exists.
The ready marker is fail-closed on missing or ambiguous geometry shapes.

## Rejected iterations

`reports/runtime/wp986-identity-overlay-rpcs3-0001` passed the ordinary route
without fatal or allocation diagnostics but never armed the overlay. V1 used
exact sequence and traversal values as identity keys; those are frame
observation coordinates and drifted. No overlay trace, ready marker, or door
readback was accepted.

`reports/runtime/wp986-identity-overlay-rpcs3-0002` used the stable geometry
shape key and passed the complete ordinary route, selected and natively
submitted all eight labels, and captured a readback. It retained the source's
strict `LESS` comparison, however, after that same source had already written
depth. All eight equal-depth copies produced zero exact palette pixels. This
rejects the depth comparison, not source identity or native submission.

## Accepted evidence and consequence

`reports/runtime/wp986-identity-overlay-rpcs3-0003` is the accepted v3 run.
It reached Azura's Coast (16,4), completed the ordinary POV route, selected and
submitted all eight identities, captured the overlay readback, and produced no
fatal, `CELL_ENOMEM`, or `std::bad_alloc` diagnostic. All nine formal checks
pass for the hash-locked stage, linked image, route, trace, native submissions,
palette raster, dominant regions, and readback wait.

Four colors remain visible after ordinary occlusion and overlay ordering:

- cyan, shape `(3004 vertices, 2509 triangles)`: 101,382 pixels, full-frame
  bbox `(0,0)-(1279,719)`;
- green, first `(175,296)` occurrence: 79,948 pixels, bbox
  `(688,0)-(1109,473)`;
- yellow, shape `(134,180)`: 48,996 pixels, bbox
  `(812,114)-(1229,375)`;
- orange, shape `(932,987)`: 193 pixels, bbox
  `(484,367)-(686,589)`.

The cyan mask visually follows the long detached shipwreck rails and hull-like
pieces across the frame. This is a visual screen-region inference, not a
semantic mesh-name proof. Red, blue, magenta, and white are completely
occluded in the final ordered overlay and are not promoted to semantic
identities.

WP-987 may now perform one release-disabled suppression A/B of only the
`(3004,2509)` geometry shape while retaining every other ordinary source. That
will test whether it causes the detached shipwreck geometry and whether its
removal exposes a coherent scene; it must not become a production repair
without positive evidence.

No WP-986 hardware package exists or is requested. RPCS3 evidence is not
physical PS3 proof. Single-player and TES3MP retain separate physical
start-to-visible-world gates over their shared engine, RSX, input, display,
and content implementation; TES3MP additionally retains its session/network
layer. WP-955 v1.84 remains the sole pending physical target. CECHA/B remains
deferred.

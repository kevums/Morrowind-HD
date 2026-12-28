# ADR 0094: Use branch-free terrain lighting on PS3

## Decision

Compile the PS3 `terrain_base` vertex program with seven literal primary
point-light accumulations instead of a bounded dynamic loop. Preserve slot-zero
directional diffuse and specular lighting. Omit point-light specular, matching
the established branch-free world-shader policy. Treat point-specular constants
optimized out by the compiler as optional during reflection and upload.

The branch-free program is the release default. It does not require a sentinel
and uses the production `terrain_base` fragment program and real Morrowind
terrain textures.

## Evidence

WP1101 proved the LAND geometry, placement, depth, culling, and final color
writes with a constant fragment. WP1102 then proved CPU BC1 decoding, native
texture upload, RSX sampling, and interpolated terrain UVs while the production
lighting composition remained black. Static comparison found the remaining
dynamic loop in `terrain_base.vcg`; the pinned PS3 Cg compiler is already known
to lower that form to unsupported `BRA/ARL` control flow.

The accepted WP1103 RPCS3 run uses EBOOT SHA-256
`31bd39d9b9991022229933fa2723e2590b0ca0ab50605c19bd01686efe13faa1`.
It loads only `Morrowind.esm`, completes the canonical single-player route into
Seyda Neen, records the branch-free release marker once, submits 469 world draws
and 210 geometry uploads, and records no fatal, `std::bad_alloc`, or CELL ENOMEM
event. The production panorama shows normally textured ground, buildings, and
an NPC. Its PNG SHA-256 is
`96c4cabecb8550b6a4a9b3809659c42530952a5809a27ca388e4103c7616814f`.

The first WP1103 revision was rejected because reflection still required all
eight legacy terrain specular constants after the compiler optimized point
specular out. Revision 2 requires the directional entry and guards absent point
entries; it clears native-world initialization and the canonical gate.

## Remaining boundary

This is RPCS3 implementation evidence, not physical-PS3 proof. Kevin's physical
observation remains limited to cabin or wooden-door geometry. The captured sky
and distant background are still blank white, and foliage has not been
established, so broad-world completion remains open. No WP1103 hardware package
exists or is requested. TES3MP remains separately open and deprioritized.

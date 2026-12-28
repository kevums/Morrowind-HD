# WP-130B staged lit-interior gate

## Outcome

Proceed with the direct render-record route, with the one-batch constraint kept
explicit. Seven authentic static references from `Seyda Neen, Census and Excise
Office` now render together through the certified `world_lit` shader and native
RSX path. The scene uses the source cell's ambient and fog colors, all three
nearby `Flame Light` references, five real NIF models, and twelve source
textures. Pinned RPCS3 completed the full RSX probe with zero guest failures,
and the whole-scene image comparison passed.

This completes the staged multi-object and point-lit half of WP-130. It does not
claim that the complete 268-reference cell or the live OpenMW/OSG extraction
boundary is finished.

## Authentic cell composition

The fixture is derived from the user's `Morrowind.esm` and `Morrowind.bsa`, kept
outside source control. It places three room-corner modules, one entry module,
one side module, one table, and one chair using their actual ESM reference
positions and rotations. Static rotations match OpenMW's
`Rz(-z) * Ry(-y) * Rx(-x)` conversion rather than a conventional positive-axis
Euler transform.

The view starts at the established trace position and yaw. Cell ambient is
RGB `(55, 45, 45)`, fog is RGB `(39, 47, 56)`, and the three point lights use
the source `Flame Light` color `(255, 140, 40)`, radius 128, and OpenMW's default
interior linear attenuation of `3 / radius`.

The seven model instances contain 50 source shapes. Nine collision shapes are
excluded by the exporter. Three carved-detail strips resolve to a different
ambient material and are explicitly excluded rather than silently rendered
under the shared material. The remaining 38 shapes retain 38 logical direct
records.

## Repeat-safe physical lowering

The first physical design submitted 41 vertex-array batches. In RPCS3 every
silhouette and depth write appeared, but only the first world-textured batch
retained valid color; later batches were black. A full-white ambient control did
not change the symptom. This remains an emulator observation, not a claim about
PS3 hardware.

The accepted lowering packs one copy of each source texture into an 848x646
linear A8R8G8B8 atlas with one-pixel wrap gutters. Instead of expanding a long
repeated texture into a potentially over-limit strip, the host tool splits
triangles at integer UV tile boundaries and remaps each resulting polygon into
the corresponding atlas region. This raises geometry from 1,628 compatible source
triangles to 2,890 physical triangles while keeping the atlas below the RSX
4096x4096 limit.

| Measure | Result |
|---|---:|
| Object instances | 7 |
| Source shapes / logical records | 50 / 38 |
| Logical records / physical RSX batches | 38 / 1 |
| Physical vertices / indices / triangles | 8,670 / 8,670 / 2,890 |
| Vertex / index / texture bytes | 450,840 / 17,340 / 2,191,232 |
| Total runtime fixture payload | 2,659,412 bytes |
| 4,096 record extractions | 19,855 us (4.847 us/scene) |
| 4,096 record replays | 6,216 us (1.518 us/scene) |

The timings are translated PPU measurements under RPCS3 for cache-resolved
records. They exclude host conversion, OSG traversal, RSX execution, and
physical-console performance.

## Image and runtime evidence

Pinned RPCS3 `0.0.42-19745-2dc6cf01` ran at 1280x720 and reported 38 logical
draws, one physical batch, three point lights in the fixture, matching record
and replay hash `0xd8e0cd9e7285843b`, and zero guest failures. The deterministic
CPU reference was corrected to match the certified shader's vertex-lighting
model; this reference-only correction did not change the tested PS3 binary.

| Image check | Result | Required |
|---|---:|---:|
| Silhouette IoU | 0.9993 | >= 0.90 |
| Bounding-box maximum delta | 0 px | <= 2 px |
| Centroid distance | 0.134 px | <= 2 px |
| Union RGB MAE | 0.0129 | <= 0.06 |
| Luminance correlation | 0.7647 | >= 0.70 |

Canonical emulator evidence is under
`reports/runtime/wp130b-rpcs3-20260813-212451`. The PPM SHA-256 is
`967fe20a19074ca0f87998f89fb3a1b5f236270226b843d6f9b3ff57410923f5`;
the TTY log SHA-256 is
`987b1c3085aa9f8a1e67a84bd36ed8cffe9f0554e5cd27a65cc267b0aba909b6`;
and the RPCS3 log SHA-256 is
`d237982481eb529c28542126e70001167c880bdc97d0bdf0420c5e000853b070`.

The nonredistributable `wp130b-v0.10` rolling update still contains exactly
`PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its tested finalized package SHA-256 is
`f8cbb98843b88212d63839602153bb0741421249b3b03a071883b113888e87d8`.

## Source-control and next boundary

No game asset, converted header, texture, or image is tracked. A clean fixture-
free PS3 build reproduced ELF SHA-256
`f034572fb0c5019b6efdcfee4f6b92cb8ce65c044df282b71c961c003b57e474`
and contains none of the cell name, source hashes, or texture names. Host CTest
passes 5/5, Python renderer tests pass 13/13, and both no-assets and donor-import
policies pass.

WP-130C now moves these scene types to the live OpenMW/OSG resolved render-leaf
boundary. After that, coverage can expand beyond the seven-reference subset and
the renderer must decide how to lower multiple material classes without relying
on the RPCS3-invalid multi-batch behavior. No physical-console request is
justified yet; HDMI frame-packed 3D negotiation remains the first clearly
hardware-only gate.

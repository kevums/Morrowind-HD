# WP-130L outdoor world replay

Status: `rpcs3_outdoor_world_consumer_complete_live_caster_capture_open`;
evidence level: `live_exterior_main_camera_capture_replayed_by_native_RSX`.

## Outcome

The native PS3 world consumer now accepts scene-neutral schema-1 captures
instead of duplicating the Census Office fixture counts. The common parser
still validates the complete container, section bounds, resource references,
packet records, triangle total, and exact byte length. The consumer adds the
probe-specific requirement that geometry, textures, packets, and triangles
are all nonzero.

The isolated live-cull launcher now supports `interior` and `exterior` modes,
with `interior` retained as the default. Exterior mode starts in Seyda Neen and
runs the existing bounded exterior startup script.

## Capture and replay result

The chosen live OpenMW callback contains 242 perspective `world_lit` packets,
184 referenced geometry resources, 63 referenced textures, and 23,776
triangles in 6,738,540 bytes. The bridge visited 267 leaves, rejected 25 under
its finite policy, and emitted the remaining 242. All 12,450 frame-texture
lookups hit. Every packet resolved three shadow bindings, all three sampler
values, and all three matrix values.

The host corpus replay consumed the exact file and reproduced all resource,
packet, triangle, and byte totals. Its fixture SHA-256 is
`d4d1204b60c6a78dc55e4848d82ca32ca812fd34b20228d710ea0965ae3c111e`.

## RPCS3 result

The v0.37 binary ran three consecutive times on pinned RPCS3
`0.0.42-19745-2dc6cf01`, firmware 4.93. Every execution accepted all 242 world
draws with zero rejects, sampled 2,302/2,304 pixels as non-clear, and produced
the same sample/image hashes: `0x4416068af4c25639` and
`0xee8f54b472e5d42f`.

The first execution completed the entire probe with zero failures. The next
two passed the active outdoor gate and then hit the already documented RPCS3
native-depth-as-texture stress flake. Production shadows use color-encoded
depth, so this later emulator-only failure is outside the active result.

The retained frame is
`reports/runtime/wp130l-rpcs3-v037-outdoor-run1/openmw_ps3_wp130l.png`, SHA-256
`d45dd853711f7f02c4057bf61389f43151c29b5fd4d8754d8cacb2b0f865f49d`.
The camera is extremely close to a wooden exterior wall with adjacent Seyda
Neen structures visible at right. It proves visible outdoor geometry and
texturing, not scenic or distant-terrain coverage.

## Evidence boundary

The selected snapshot is the perspective gameplay pass. It carries all three
shadow bindings and matrix values used by that pass, but it contains zero
orthographic draws because schema 1 stores only one callback snapshot. The
three OpenMW caster traversals are therefore not retained. The native replay
clears its borrowed maps to neutral and does not prove live outdoor shadow
production, non-neutral sampled depth, or distinct live cascades.

Frame-packed stereo, frame rate, physical-console behavior, and distant
terrain scalability remain unclaimed. No physical-console action is requested
at this checkpoint.

## Rolling update

Release and ASan/UBSan OSG CTest suites each pass 9/9, the renderer evidence
suite passes 43/43, and the strict PS3 GCC 13 build succeeds with warnings as
errors.

`wp130-v0.37-outdoor-world` remains a two-file update containing only
`PARAM.SFO` and `USRDIR/EBOOT.BIN`. The final package SHA-256 is
`112bc838aec6f8e7354fa64b67220b4dce5324acb596b12ac52994f338282414`;
the EBOOT SHA-256 is
`2b7a85457deaf32d495f8613a21a36bace01733f9c273df7d269c3cfe496287f`.

## Next gate

Record a bounded per-callback summary of the live cull stream, identify the
three orthographic producer passes and their finite shader permutations, then
extend the container to replay those casters before the perspective consumer.

# WP-130M live shadow-cascade handoff

Status: `rpcs3_live_two_cascade_handoff_complete_performance_open`; evidence
level: `live_OpenMW_orthographic_producers_sampled_by_native_RSX_world_pass`.

## Outcome

The native PS3 probe now retains OpenMW's real outdoor shadow-caster callbacks,
renders them into color-encoded RSX shadow targets, and samples those targets
while replaying the associated Seyda Neen perspective pass.

The bounded callback census found two adjacent orthographic traversals. Each
contains 859 accepted caster packets, 337 referenced geometry resources, 93
textures, and 68,512 triangles. Five additional shader permutations remain
outside the finite path and are rejected before fixture emission.

The pair analyzer proves the fixtures share byte-identical resources and differ
only at projection element 10 and model-view element 11 in every packet. The
second pass is reconstructed exactly from the first with projection[10] =
`1.1022076250810642e-05` (`0x3738eb75`) and modelView[11] += `30.48046875`
(`0x41f3d800`). CMake verifies the embedded base fixture against the analyzer's
SHA-256 before accepting the transform.

## Native replay result

The first caster pass uploads one shared set of 337 geometry and 93 texture
resources. The second pass reuses those handles. Both submit 859 `ShadowAlpha`
draws into separate 256x256 maps; each map contains 19,275 non-white pixels.
The unused third finite slot stays neutral. The subsequent perspective replay
resolves all three frame textures and submits 232 `WorldLit` packets with
shadow sampling enabled.

The complete active workload is 1,950 accepted draws with zero rejects, 515
geometry uploads, 154 texture uploads, and 669 retirement/reclaim operations.
No resource bytes remain resident or allocated afterward.

Long caster bins now reserve FIFO headroom using PSL1GHT's context callback,
and immutable shadow microcode is bound once per cascade. A conservative full
producer fence remains every 64 shadow draws: 26 synchronous stalls in this
capture. That makes this a correctness result, not a performance result.

## RPCS3 result

Pinned RPCS3 `0.0.42-19745-2dc6cf01` passes the active live gate in three
executions. All three produce 2,302/2,304 non-clear main samples, sample hash
`0xd4ef8fb8f358a1a6`, and image hash `0x9bed6554d88387d3`. No run reports an RSX
FIFO error, Vulkan fatal, or draw reject.

The first shadow-map hash is `0x61a1fa34826c3ccb` on the first execution and
`0x7df4b272aec77208` on the two warm executions. Coverage stays 19,275 pixels;
the second and neutral-map hashes remain stable, and the sampled main image is
identical. Cold/warm shadow-map identity is therefore not claimed.

The first execution completes the full probe. The next two pass the active
gate and later stop in the existing RPCS3 warm-cache render-target stress test.
That later legacy result does not invalidate the completed color-encoded live
shadow handoff.

The retained frame is `reports/renderer/wp130m-live-cascade.png`, SHA-256
`9d445d08faf1ad71499b685b31ac4bbe89ee0fa1808b10a5f6dce871989061e8`.
Its camera remains very close to a wooden wall. It proves a visible shadow-
sampled outdoor world replay, not scenic coverage or shadow quality.

## Evidence boundary

This checkpoint proves two live OpenMW caster traversals, exact finite split
reconstruction, distinct populated native maps, frame-texture resolution, and
sampling by the live perspective consumer. It does not prove a third live
cascade, visual shadow quality, distant terrain, frame rate, frame-packed
stereo, or physical-console behavior.

The v0.50 artifact embeds cache-only captured game data. It is a local test
package, not a redistributable build. No physical-console action is requested.

Release and ASan/UBSan CTest suites each pass 9/9, including the OSG bridge
tests. The renderer evidence suite passes 50/50, both capture scripts pass
shell syntax validation, the pair analyzer regenerates its exact manifest, and
the PS3 GCC 13 warnings-as-errors build succeeds.

## Rolling update

`wp130-v0.50-live-cascade-baseline` remains a two-file rolling update containing
only `PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its package SHA-256 is
`38d8e0653f5ef6b003664c5c25be8a4cb9eaa0eed44b697ecca81d2ca1dd77c9`;
the EBOOT SHA-256 is
`4370e582ab50771e7d2fc9df9db8d12a25d5b7fe2d12d178ab455b1679b4aa00`.

## Next gate

Replace the 26 synchronous shadow submission stalls with a measured
asynchronous producer strategy while preserving the exact two-map handoff.
Frame-packed stereo remains the first likely physical-console-only gate later.

# WP-130I live OpenMW world replay

Status: `rpcs3_live_world_replay_complete`; evidence level:
`cache_only_named_OpenMW_capture_replayed_by_native_RSX_backend`.

Supersession note (2026-08-14): this report preserves a valid historical
single execution, but repeated v0.33 reruns later produced 0-9 non-clear
samples. It must not be cited as a stable runtime baseline. WP-130K/ADR 0020
supersedes its repeatability claim with three visible live-world executions.

## Outcome

The native RSX path now renders a complete, perspective-camera Census and
Excise Office snapshot captured from the pinned OpenMW runtime and official
Morrowind data. The capture contains 168 live geometry records, 99 diffuse
textures, 280 `world_lit` packets, and 21,795 triangles. It is not a synthetic
reconstruction: matrices, per-packet lights, materials, alpha state, texture
state, and three canonical shadow bindings all originate at the live OSG cull
boundary.

The official-data fixture is cache-only. Neither its 6,639,332-byte binary nor
any Bethesda image/mesh payload is tracked. The repository contains the
strict serializer, replay reader, hashes, counts, and bounded verification
contract needed to reproduce the local test.

## Capture and bridge corrections

Live OpenMW invokes the world-bin callback for more than one camera traversal.
The collector now prefers a perspective traversal over the larger
orthographic shadow traversal, then chooses the most complete candidate of the
same camera class. The selected snapshot has 280 perspective draws and zero
orthographic draws.

OSG composes row vectors while the finite Cg ABI uses column vectors, so every
projection, model-view, texture, and shadow matrix is transposed once at the
bridge boundary. A new off-diagonal host test locks translation and
perspective placement. Exact permutation inputs also prevent a globally bound,
passive texture at unit 28 from rejecting otherwise supported draws; the three
active shadow units remain strict.

Lights, emissive/specular multipliers, and alpha state moved from the frame
record to each draw packet because live OSG changes them within the frame.

## Bounded replay format

`OMWPS3LW` schema 1 is an explicitly little-endian stream with fixed-size
header, frame, geometry, texture, and packet records. It caps the stream at
512 geometry records, 256 textures, and 4,096 packets. The reader rejects
non-finite values, invalid enums, bad byte counts, out-of-range indices,
unsupported programs, incomplete shadow handles, truncation, and trailing
data. Every partial backend upload is released on failure.

The selected binary hashes to
`1b17917db37d88a223ef4a1f01e679a92291d34c8be67013ddb12aa52a2f8530`.
An independent capture from the final strict preload reproduced both that
binary hash and the JSON hash exactly.
Host replay consumed all 6,639,332 bytes and reproduced all 168 geometry
uploads, 99 texture uploads, 280 packets, and 21,795 triangles.

## Native RSX result

Pinned RPCS3 `0.0.42-19745-2dc6cf01`, firmware 4.93, replayed the same snapshot
at 1280x720 with zero guest failures:

- 168 geometry and 99 texture uploads;
- 280 accepted draws and zero rejected draws;
- eight bounded FIFO flushes and eight packet-boundary rotations in the
  original 1 MiB command arena;
- three frame-texture registrations;
- 267 retirements and 267 reclaims with zero forced stalls;
- zero resident and allocated world bytes after collection; and
- 2,016 non-clear samples out of 2,304, with image hash
  `0x65f9af7a320f7b6c`.

The rendered Census Office readback is retained locally at
`reports/runtime/wp130i-rpcs3-v033-live-world/openmw_ps3_wp130i.png`.
TTY SHA-256 is
`4c361746a7d8b8eb6033f80877ba98708596cd3862763e4e8aa2feb97b94412f`;
RPCS3 log SHA-256 is
`494376f5ff7eeca0b846cf0cb7e2e9ca8a69f6da715abf02da3ab22db9534c67`.

Fragment microcode constants must be patched before binding the RSX-local
program, and alpha changes require a rebind after each patch. The corrected
backend follows that ordering. It publishes every 32 accepted draws and
rotates before a state-heavy packet can straddle PSL1GHT's reserved FIFO jump
slot.

## Shadow evidence boundary

The replay proves that all three canonical cascade handles reach the native
consumer. It does not contain a shadow-caster pass, so the borrowed surfaces
are blank. A dedicated `shadowContribution` constant is therefore zero only
for this replay probe; production calls default to one and retain normal
shadow sampling. This is an explicit test boundary, not a gameplay shader
approximation.

Distinct outdoor cascade contents, bias/comparison correctness, frame-packed
stereo, frame rate, and physical-console behavior remain unclaimed. No
hardware action is requested at this checkpoint.

## Rolling update and verification

`wp130-v0.33-live-world` remains a two-file rolling update containing only
`PARAM.SFO` and `USRDIR/EBOOT.BIN`. Its finalized package SHA-256 is
`474c57615575ed5a7c2e8ede7457bc70a8403628a5fa51aaa1faa1f67890c553`;
the EBOOT SHA-256 is
`297b9234f59f6d244eba8a1ecdafb12d04948ca909f669b479d6806f42701bd9`.

Release and ASan/UBSan OSG suites each pass 9/9. The strict PS3 GCC 13 build,
offline shader lock, host corpus replay, and full RPCS3 probe all pass.

## Next gate

Capture an outdoor main-camera frame together with the native shadow-caster
producer, allocate three distinct cascade targets, and verify their contents
and sampling before beginning the broader outdoor/terrain path.

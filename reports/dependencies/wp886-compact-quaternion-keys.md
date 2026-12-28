# WP-879–WP-886 compact quaternion-key fix

The deliberate first-to-third-person transition now passes the strict owned-GOTY RPCS3 gate. WP-886 v1.65 loads all three masters, presents and independently reads back the native world frame, completes the outer player NPC rebuild in order, and emits no `bad_alloc` marker.

## Root cause

The failure was not the camera handoff, audio queue, obsolete first-person root, resource cache, model assembly, archive stream, or keyframe-holder wrapper. Successive allocation-light probes narrowed it to `Reader::parse()` of `meshes/xbase_anim.kf`, then to a `NiKeyframeData` linear rotation map.

The failing v1.64 map had 1,529 entries. `KeyT<osg::Quat>` occupied 96 bytes because it stored a value plus two tangents, making each time/key pair 104 bytes. The map therefore requested 159,016 bytes while only 172,032 page-granular guest bytes remained. Quaternion NIF reading and quaternion interpolation never consume those tangent fields; interpolation uses `mValue` and `slerp`.

WP-886 adds a PS3-only `KeyT<osg::Quat>` specialization containing only `mValue`. Rotation-map entries fall from 104 to 40 bytes. Float and vector maps keep the existing tangent-bearing layout, and the TCB construction path remains well-formed.

## Measured result

The compaction benefits both the persistent first-person keyframe holder and the replacement third-person parse:

- Third-person preload headroom rose from 1,024,000 bytes in v1.64 to 11,247,616 bytes in v1.65.
- At the formerly failing record-92 reserve, headroom rose from 172,032 to 11,247,616 bytes and the element size fell from 104 to 40 bytes.
- All 104 NIF records parsed, leaving 9,281,536 bytes.
- The full NPC rebuild completed with 9,150,464 bytes available.
- The strict result was `WP795=1`, `WP800=1`, `WP805=1`, `WP875=1`, with zero bad-allocation lines.

The passing EBOOT is SHA-256 `5aa5e223d288d58b77ea9529475f59e577c0332ede8a2e240af5dca2f2de9087`. The finalized RPCS3-only package is 21,010,832 bytes with SHA-256 `2bf7a8c28c933b8fa6bb439f6bf82c5a07a0e620cf5d7249434fbf9bc2875525`.

## Test controls

The first v1.64 launch attempts failed before guest entry because the host Vulkan driver exhausted VRAM and RPCS3 then encountered a host exception while WSL retained build cache. Dropping only WSL file caches removed that host-memory confound without stopping the Windows TES3MP server or the user's WSL shell. The useful v1.64 comparison and passing v1.65 run used RPCS3 OpenGL with the static PPU interpreter; the emulator setting was restored to Vulkan afterward.

The strict runner was also corrected to perform ordered matching against `TTY.log` when present. RPCS3 mirrors guest TTY output in `RPCS3.log`; concatenating both could falsely continue a failed sequence across the duplicate copy.

Forty-five targeted overlay, staging, runner, and evidence tests pass. No physical PS3 test is requested at this point because RPCS3 reproduced the failure and verified the exact implementation fix. Hardware should be used later for native performance, allocator parity, and controller/camera validation rather than for this resolved boundary.

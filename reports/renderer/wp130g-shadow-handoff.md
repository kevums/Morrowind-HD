# WP-130G canonical shadow handoff

Status: `host_packet_path_complete`; evidence level:
`live_openmw_mono_capture_with_recording_backend`.

## Outcome

The complete live Census Office world cull now reaches the native packet
boundary. All 721 leaves resolve, all 721 map to the locked `world_lit`
program, and all 721 submit to the bounded recording backend as 44,351
triangles. There are no leaf, shader, program, resource, frame-texture, or
backend rejections.

The immutable working set is unchanged from WP-130F: 284 geometry residents
occupy 1,143,302 bytes and 100 decoded diffuse residents occupy 5,820,416
bytes. This isolates the advance to the frame-owned shadow handoff rather than
changing content or shader selection.

## Canonical cascade contract

Every draw still reports desktop source mask `0xe0000001` (diffuse unit 0 and
shadow units 29–31), but those numbers are provenance only. The native packet
contains three `ShadowCascade` handles at canonical indices 0–2 and three
corresponding 4x4 matrices. A backend resolves each handle from the OSG texture
identity registered by the frame's shadow producer.

The capture completed 2,163 lookups (721 x 3), all successful. Only one unique
texture identity was adopted because this indoor configuration supplies the
same fallback shadow texture to all three roles. This proves canonical role
ordering and handle propagation; it does not prove three distinct depth maps
or their rendered contents.

OpenMW's three sampler uniforms were present in ordinary resolved state. Its
three matrices are added to a previously culled view-dependent `StateSet`, so
they are not present in OSG's cached uniform stack. The capture probe publishes
those exact late `shadowSpaceMatrix0..2` values as they are added. The rolling
source overlay now publishes them directly from `MWShadowTechnique`, avoiding
preload interposition in a source build.

## Fail-closed behavior

- a mapped draw with unclassified extra units skips as
  `unsupported_auxiliary_textures`;
- three classified textures without producer handles skip as
  `unresolved_frame_texture`;
- duplicate units, missing matrices, and a source-mask mismatch skip before
  native submission; and
- only a backend allocation or submission refusal aborts traversal.

The recording backend's 16-entry adoption table is bounded. It assigns opaque
host handles only; it is not an RSX allocator.

## Evidence

- live OpenMW revision: `f4bec41444214a7903bebd178389ca22ca13f646`;
- tracked capture SHA-256:
  `37e0ad276debe7c055f33f00253a76d739c77f379c73ffd194d7cd035d99e289`;
- capture preload SHA-256:
  `2975dfa484969f355ded63995955cae5c47286870d40f78c47a1179eda8d587f`;
- bounded run: 20 seconds, peaceful OpenMW shutdown; and
- official Morrowind, Tribunal, and Bloodmoon data remained untracked.

## Verification

- pinned OSG Release CTest suite: 8/8 passed;
- AddressSanitizer and UndefinedBehaviorSanitizer CTest suite: 8/8 passed
  with leak detection enabled;
- renderer Python suite: 19/19 passed, including the WP-130F-to-WP-130G
  packet-boundary delta;
- GCC 13.3.0 `-Wall -Wextra -Wpedantic -Werror` build passed;
- the rolling source overlay applies cleanly to pinned OpenMW 0.51.0;
- both required preload interposition symbols are exported;
- no-assets and donor-import policies passed; and
- the clean PS3 cross-build remains byte-identical at SHA-256
  `f034572fb0c5019b6efdcfee4f6b92cb8ce65c044df282b71c961c003b57e474`.

## Evidence boundary

- Packets were accepted by a host recorder, not emitted as RSX commands.
- One shared fallback shadow texture is not a real three-cascade result.
- Matrix publication is mono capture instrumentation. Stereo requires separate
  per-eye or deliberately shared per-frame state according to the selected
  frame-packed policy.
- The nested foreign-callback bin remains unclassified and untraversed.
- No PS3 executable changed, so no new RPCS3 package is justified.
- WP-130B v0.10 remains the current runtime package.
- No physical-hardware request is justified at this checkpoint.

## Next gate

WP-130H must implement the concrete bounded RSX resource/command backend for
these packets, then exercise a distinct outdoor shadow-target capture before
claiming cascaded-shadow correctness.

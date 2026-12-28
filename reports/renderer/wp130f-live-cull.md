# WP-130F live OpenMW world-bin capture

Status: `live_cull_complete`; evidence level:
`official_openmw_runtime_and_user_owned_census_office_host_verified`.

## Outcome

The named `OpenMWPS3WorldBin` route now runs inside an official OpenMW 0.51.0
Linux process at `Seyda Neen, Census and Excise Office`. Its first complete
cull traversed 721 leaves, emitted 721 resolved draws, and mapped all 721 to
the locked finite `world_lit` permutation. There were no rejected leaves,
unknown programs, shader-map failures, or extraction aborts.

The bounded native resource layer made 284 geometry/primitive pairs and 100
diffuse images resident. Geometry occupies 1,143,302 bytes (1,042,184 vertex
bytes plus 101,118 index bytes), and decoded base-level textures occupy
5,820,416 bytes. The 721 shader lookups produced one miss and 720 hits.

This is the first complete live OpenMW cull through the OSG bridge. The prior
WP-130A/B scenes were authentic content records staged outside a live OpenMW
render traversal.

## Shadow boundary discovered by the live cull

Every mapped world draw had texture mask `0xe0000001`: diffuse unit 0 plus
OpenMW's three cascaded shadow maps on global units 29, 30, and 31. The bridge
now preserves this occupancy instead of rejecting it as an unexpected extra
texture. The immutable geometry and diffuse image are lowered and cached, then
submission stops at the explicit `unsupported_auxiliary_textures` gate.

Consequently, the capture reports zero native packets and triangles. This is
intentional and does not claim a rendered frame: the PS3 frame graph must
first associate OpenMW's shadow render targets with native RSX handles and
populate the existing shadow matrices and comparison parameters.

One nested bin supplied its own draw callback and was left on its original OSG
route. Its contents were deliberately not traversed, so no leaf count is
claimed for it. The named bin does not replace the root `RenderStage` or
silently invoke foreign callbacks.

## Probe ABI finding

The first preload attempt exposed an exact OSG ABI mismatch before producing
evidence. The OpenMW OSG fork defaults standalone builds to 64-byte float
matrices, while the official runtime was built with 128-byte double matrices.
That shifted the private `osg::State` fields read by the bridge by 64 bytes.

Reconfiguring the exact OpenMW fork with `OSG_USE_FLOAT_MATRIX=OFF` made the
probe offsets equal the runtime disassembly: mode map `0x4b8`, attribute map
`0x4e8`, texture-mode list `0x5b0`, texture-attribute list `0x5c8`, and state
stack `0x5e8`. The preload build script now rejects float-matrix headers so
this SONAME-compatible but layout-incompatible combination cannot recur.

The production source overlay compiles against OpenMW's own configured OSG
headers; the preload exists only to exercise that overlay boundary without
rebuilding the complete desktop application.

## Pinned inputs and evidence

- OpenMW 0.51.0 revision: `f4bec41444214a7903bebd178389ca22ca13f646`;
- `openmw.x86_64`: 57,480,704 bytes, SHA-256
  `e90cb2181732b11ffac64eabad9b59a41b86a9a4e06758a8849a56869c1b2658`;
- runtime `libosg.so.3.6.5`: SHA-256
  `d402e6c57877aaa8fd802dd7cf2cbe1eb6b7f3903a5a856b00bcf18b3c5c1232`;
- runtime `libosgUtil.so.3.6.5`: SHA-256
  `3a97fb75cdca755685c64ef9847336b00f7cf4aac9fe2f13da5a4886c1de7796`;
- exact OpenMW OSG fork revision: `76e061739610bc9a3420a59e7c9395e742ce2f97`;
- fork source archive: 8,273,262 bytes, SHA-256
  `fa1100362eae260192819d65d90b29ec0b88fdf80e30cee677730b7a0d68637e`;
- live preload: 2,526,384 bytes, SHA-256
  `69633cd99007d87c915464c9ce4911af9d68689dfdb3875718f997acb9e9145a`;
- tracked capture JSON: SHA-256
  `d829481494dd3e9e3494f50ee3d4abfcdbcc53fa9f8a6179aaf9f752d078cc37`.

The official Morrowind, Tribunal, and Bloodmoon data stayed outside the
repository. The bounded 20-second process quit peacefully after capture.

## Verification

- pinned OSG host CTest suite: 8/8 passed;
- AddressSanitizer and UndefinedBehaviorSanitizer CTest suite: 8/8 passed
  with leak detection enabled;
- renderer Python suite: 16/16 passed, including exact 721-draw capture
  invariants;
- Release GCC 13.3.0 with `-Wall -Wextra -Wpedantic -Werror` passed;
- the source overlay applies cleanly to pinned OpenMW 0.51.0;
- the no-assets and donor-import policies passed;
- the capture and preload hashes were emitted by the capture script; and
- the clean PS3 cross-build remains byte-identical at SHA-256
  `f034572fb0c5019b6efdcfee4f6b92cb8ce65c044df282b71c961c003b57e474`.

## Evidence boundary

- This host capture proves live OSG cull traversal, finite shader identity,
  and bounded immutable resource lowering. It is not a PS3-rendered frame.
- Cascaded shadow render-target handoff and scene-global uniform population are
  the sole recorded gate before these 721 mapped draws can submit.
- The one nested foreign-callback bin remains deliberately outside the native
  bridge until its role is classified.
- No new RPCS3 package is justified because this work is host-side and does
  not change the current native probe ELF.
- WP-130B v0.10 remains the current runtime package.
- No physical-hardware request is justified at this checkpoint.

## Next gate

WP-130G must model the three live shadow render targets as frame-owned native
resources, carry their handles and cascade matrices in `NativeDrawPacket`, and
submit the 721 already-mapped world draws through a concrete bounded backend.

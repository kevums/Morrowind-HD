# First-person rendering: contract and validation

WP1332 fixes a projection aspect mismatch affecting both world and hands: native
window dimensions now update the video settings used by the projection matrix.
The real mono game matches the pinned desktop roof landmark without a settings
override and retains all 32 delayed seven-leaf hand color/depth observations.
The same saved character's open-finger grip also appears in stock OpenMW, so its
shape alone does not indicate missing skinning. Full animation fidelity and
close-wall depth remain unvalidated, as do translucent equipment, actual stereo,
Move and hardware/FPS targets. See `docs/wp1332-native-window-projection.md`.

WP1331 skips the target sequence for provably empty hand contents while keeping
the opaque snapshot and whole-root dynamic completion. Both ordinary and late
weapon-draw game fixtures pass: 32 nonempty observations after the first later
capture each retain seven color and seven depth leaves. Images show holstered
then drawn dagger/hand with scene/UI intact. Grip/animation fidelity, close-wall
depth, translucent equipment, stereo and hardware/FPS remain open. See
`docs/wp1331-empty-hand-passes.md`.

WP1330 completes coherent production source reconstruction and a full native
link. Its real-game mono fixture records seven hand/weapon leaves in each pass,
with the drawn dagger/hand visible in three later images. Animation/pose,
translucent equipment, close-wall occlusion, stereo and hardware acceptance
remain open. See `docs/wp1330-first-person-game-candidate.md`. The source
description below remains the contract; older checkpoint statements are historical.

This describes the source contract; the game first-person path is not accepted.
WP1325 adds color-write-mask packets/capture. WP1326 adds a provisional native
target API and synthetic mono/stereo probes, with an unresolved intermittent
restoration failure. WP1327 independently checks GPU depth contents and proves
the diagnostic depth reader can be wrong, but its stronger visible ordinary-draw
restoration check fails in mono and both stereo modes. Production acceptance
remains open. See `docs/wp1327-depth-readback-and-restoration.md`.
Actual hands/weapons still require extraction and opaque-producer integration.
WP1328 now separates stale raw color copies from GPU source contents and verifies
the synthetic hand color/restoration cases through an independent GPU texture
consumer. Combined with the depth oracle, this supports implementation of the
engine route; it does not enable or accept the actual callback. See
`docs/wp1328-gpu-color-visibility.md`.
Nearby particle submission and later building visibility have separate evidence
in WP1319-WP1324.

The engine's `mwrender/npcanimation.cpp` assigns `DepthClearCallback` to render
bin 12 (`RenderBin_FirstPerson`). Its callback performs the following operations:

1. Apply the automatic depth attribute with writes enabled.
2. Bind `FBO_FirstPerson`, clear depth/stencil and traverse the hand/weapon bin
   for color accumulation.
3. Bind `FBO_OpaqueDepth`, replace the bin state with disabled RGBA writes and
   traverse that bin again for depth accumulation.
4. Restore the original bin state and primary framebuffer.

`postprocessor.cpp` shows that the first-person framebuffer shares scene color
(and normals when enabled), but owns a separate packed depth/stencil renderbuffer.
The opaque-depth framebuffer instead attaches `Tex_OpaqueDepth`. Therefore clearing
the main scene depth or treating the callback as `SingleTraversalCallback` would
lose required target/pass semantics. A legitimate two-pass hand path should count
both submissions so they can be distinguished from accidental duplicate work.

`OverrideFieldOfViewCallback` already places the first-person projection adjustment
into the culled model-view matrix. Native extraction should preserve each leaf's
actual matrices, including stereo offsets, rather than deriving a replacement
projection from the world camera.

The pinned `transparentpass.cpp` currently takes a PS3 early return that performs
ordinary bin traversal. It bypasses the legacy copy from primary depth to
`FBO_OpaqueDepth` before transparency. The native implementation must provide
that producer at the corresponding boundary; reusing scene depth after all
transparent draws would not reproduce the source contract.

WP1325 resolves the live inherited `osg::ColorMask` (including OVERRIDE/PROTECTED),
carries all 16 masks into native draw packets, and restores channel writes per
UI/world/terrain/sky/shadow draw. Host extraction and actual capture/replay tests
pass, including an old-extractor negative control rebuilt against the current
packet layout. This prerequisite does not establish first-person target routing
or GPU pixel correctness for the depth-only pass.

`NativeFrameLifecycle` exposes frame start/present, dimensions and transient
readback release. The separate WP1326 `NativeFirstPersonTargets` interface now
provides target/pass operations on the RSX device. The bin extractor must still
connect it to the actual engine callbacks, with an unsupported result for
backends that cannot provide it. It must restore state on failure,
retain source alpha/depth behavior and map the depth-only pass explicitly. The
existing callback rejection must remain until that complete route is available.

At 24-bit depth plus stencil, one tightly packed depth surface is 3,686,400 bytes
at 1280x720 or 8,294,400 bytes at 1920x1080 before allocation alignment. Stereo
target layout and reuse determine the actual additional storage. Account for it
in the device's RSX memory budget and verify resize/mode-transition cleanup.
The current `allocateRenderTarget` allocates both color and depth; first-person
shared-color surfaces need depth-only ownership to avoid an unnecessary extra
color allocation. Keep the opaque-depth snapshot on the GPU; the existing
main-memory diagnostic depth readback is not a per-frame production copy path.

Required checks include ordered target transitions and two hand-bin traversals;
preserved scene color and depth; alpha-tested/translucent weapons; restoration
before later UI; both stereo eyes with the intended depth scaler; and actual
held hands/weapons against nearby walls and water. Rendering a simple triangle
or permitting the callback without these semantics does not prove this path.

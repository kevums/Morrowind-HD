# WP1320 - classify remaining nearby rejections

WP1319's fire submission and additive fog fix is committed as `867e6c69`.
WP1320 adds host inspection tools and source evidence; it changes no native
renderer inputs and runs no new PS3 candidate. The selected RPCS3 is stopped.

## Untextured chimney geometry

The closed WP1319 trace first reports `Tri_Box02` at line 722, frame 192:
MissingTexCoords, 24 positions, one primitive set, and an unnamed 1x1 texture
on unit zero. Eight models activate between the preceding captured render
pass and that rejection. Inspecting all eight finds the matching shape name
only in `chimney_smoke02.nif`. The base master maps `active_chimney_smoke02`
to that file; Tribunal and Bloodmoon do not override that activator.

This is strong bounded association evidence, not a captured live parent/model
identity. It must not be used to assign the isolated door or missing building
to this shape.

The decoded `Tri Box02` shape has 24 vertices and normals, 12 triangles, no
UVs or vertex colors, and material alpha 1. Its flags and all ancestor flags
leave the hidden bit clear. The chain has no controllers, texturing property,
alpha property, or editor-marker tag. Its only string tag is `sgoKeep`.
The separate collision copy is under a hidden RootCollisionNode; it is not
the named visible shape. Pinned NifOsg loader checks for hidden nodes,
collision roots, and marker/shadow mesh names do not skip the examined shape.

It is therefore not justified to suppress this rejection as invisible emitter
geometry. A guarded untextured-material path needs its actual resolved shader,
material and sampler state. The observed 1x1 texture alone does not prove its
pixel value, shader semantics or that a missing-UV fallback is safe generally.

## Debug drawable

The two closed records use different `DebugCustomDraw` addresses on consecutive
frames 180 and 181. Pinned `Debug::DebugDrawer` owns two such wrappers and
selects one with traversal-number parity. The wrapper renders queued developer
lines and primitive shapes using custom GL uniforms and draw calls.

The rejection diagnostic obtains vertex/primitive counts through
`drawable.asGeometry()`. This class derives from `osg::Drawable`, while its
line geometry and shape queue are separate members. Consequently the reported
zero counts do not measure those queues and do not prove an empty draw. A
future empty-draw classification must inspect the actual queues; nonempty
debug drawings require their own native contract. No rejection is suppressed.

## Host validation and limitations

The host-only NIF inspector builds nifly from unchanged pinned commit
`134124c2b6e6e369897abb3dc62e16e74629014e`, with one GNU C++ 13.3.0 compiler
job. It emits node/property metadata and aggregate counts without exporting
geometry or textures. Original owner files remain unchanged.

Independent synthetic visible, hidden and missing-UV triangle controls pass;
an invalid header fails without emitting partial JSON. The first compile
needed an explicit `Particles.hpp` include, fixed before the successful build.
The original one-texture-slot OpenMW fixture exposes a limitation in this
pinned nifly decoder: it unconditionally reads five legacy texture slots.
That rejection is retained as a negative check, and equivalent five-slot
fixtures with four disabled slots pass. No owner NIF is rewritten. Also,
nifly's PrepareData removes invalid triangles, so decoded counts are not an
independent raw-index integrity audit.

Final host checks are in
`artifacts/diagnostics/wp1320-nif-render-state-v1/host-checks-final`.
All eight model metadata results and master identities are in
`artifacts/diagnostics/wp1320-activation-model-candidates-v1`.
The compact tracked evidence, hashes and source locations are in
`reports/renderer/wp1320-nearby-rejection-source-review.json`.

Build and check with:

```sh
bash scripts/build-nif-render-state-inspector-wp1320.sh NIFLY_SOURCE FRESH_BUILD_DIR
python3 tools/check_nif_render_state_inspector_wp1320.py \
  --inspector FRESH_BUILD_DIR/openmw_ps3_nif_render_state_inspector \
  --output-root FRESH_CHECK_DIR
```

Nearby visual acceptance, settled-scene visibility, actual flame/smoke
appearance, first-person depth routing and physical frame-rate targets remain
open. Distant terrain/object paging remain disabled in the correctness fixture.
WP1312 v2.37 remains the hardware reconnect test package.

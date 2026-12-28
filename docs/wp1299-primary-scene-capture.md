# WP1299 primary scene capture and rejection details

WP1298's main-view readiness failed because it required the default framebuffer.
The pinned OpenMW RenderingManager names the primary viewer camera `SceneCam`;
PostProcessor assigns it FRAME_BUFFER_OBJECT even when optional postprocessing
is disabled. WP1299 requires this named primary view camera and perspective
projection, independently of target type. It still waits for eight different
frames with actual main-scene terrain submissions before capturing the presented
buffer. The old schema-1 analyzer rule remains intact for preserved WP1298 data.

The census is now bounded independently: at most 1,024 observed callbacks, 96
logged pass rows, or 16 main-terrain frames. Reaching a limit stops the wrapper's
per-draw observation work. Counters reset with renderer initialization. All draw
forwarding and rejection behavior remains unchanged.

Up to 32 main-scene rejection details identify the leaf/drawable class, name,
dynamic flag, geometry size, bin callback, named state stack, program and resolved
texture bindings. Each detail bounds named-state/texture traversal to 16 entries
and names to 160 characters. Bin-only rejections do not claim a resolved leaf
state. These records diagnose missing nearby draws; they do not authorize ignoring
texture units or skipping callbacks.

Build entry: `scripts/build-openmw-primary-scene-capture-wp1299.sh`, with the
existing cumulative build/restoration transaction. Expected output directory:
`artifacts/diagnostics/wp1299-primary-scene-capture-nativepack-v1`, raw filename
`openmw-wp1299-v1-raw.elf`. Use the generic WP1266 packager only with the actual
successful build's raw SHA and OPD size.

Stage from the unchanged WP1297 fixture using the WP1298 stager with explicit
output/image paths, verified EBOOT SHA, `-WorkPackage WP-1299-NEARBY-RENDER-CENSUS`
and `-PrimarySceneCapture`. Run the WP1297 runner with those identities, runner
label WP-1299, analysis filename `wp1299-nearby-result.json`, and
`-DiagnosticCensus`. The enable sentinel and guest readback filenames retain
their WP1298 names so existing backup/restoration handling remains applicable.

Fifteen Python audit tests pass, including schema-2 primary FBO acceptance and
rejection of orthographic/nonprimary/unrelated cameras. The host policy test also
covers the independent observation limits. The configured PPU compiler passes
`tools/check_nearby_census_ppu_wp1299.py` without writing an object; the full
restarted executable link and packaging also pass, including 13 restoration
checks, inline savres and 585 linked imports. The 409-payload stage is verified.
Runtime `reports/runtime/wp1299-primary-scene-capture-rpcs3-0001` passes all 34
nearby/capture checks. The presented frame is captured at frame 268 after eight
main-terrain frames. All 409 payloads verify after the run; the saved input record
is restored. See `reports/renderer/wp1299-primary-scene-capture.json` and ADR 0381.
The first compile attempt exposed a
non-const-only State stack accessor and a callback lacking Object::className;
the trace now uses the non-mutating stack read through State& and bounded RTTI
type names. Its failed log is preserved and all 13 originals were restored.

Source trail for the 21 terrain-related rejections: the WP1298 TTY reserves unit
15 for the opaque-depth texture. `PerViewUniformStateUpdater::apply` binds that
texture on the root cull state. `OsgRenderLeafBridge` currently requires exactly
mask 0x3 for terrain blend contracts, before identifying other global samplers.
The next rejection trace includes unit 15 and will confirm whether this explains
the live failure. Do not broadly discard extra texture units: normal/material
maps and shader-required global textures have different obligations. The two
unsupported bin callbacks may correspond to the PostProcessor-installed
TransparentDepthBinCallback and distortion callback; verify their runtime types
and required native equivalents before changing admission.

Pinned OSG SceneView::cull sets RenderInfo's view from the viewer camera, supporting
the primary-camera pointer comparison. This remains diagnostic identification,
not proof of actual RSX framebuffer binding. Keep distant land disabled in testing.

The reviewed image shows terrain/rock, water, wooden platform/rails, sky and fixed
HUD, with abrupt angular terrain material boundaries. Census still rejects all 21
blend leaves per main frame. This establishes exterior capture, not correct
terrain blending or all nearby objects/animation. The fog start differs from
WP1298, so identical config/save alone did not hold weather fixed.

The 32 rejection details were exhausted inside the primary cabin scene before
terrain readiness. Gate details on main-terrain frames in WP1300. The observed
callback types are TransparentDepthBinCallback and DepthClearCallback (not the
previously suspected distortion callback); DebugCustomDraw is the unsupported
drawable. These cabin details do not prove exterior terrain texture bindings.

## Banner warning source trail

Read-only inspection of the three owned masters resolves all 12 IDs responsible
for WP1298's 11,704 animation warnings to ACTI banner definitions using
`OutsideBanner`. Bloodmoon overrides that script. It requests idle/wind animation
groups according to weather and random choices while gameplay is active.
The warnings therefore do not establish missing enemy/NPC meshes.

Scene::loadCell registers local scripts before PS3 object insertion/residency.
Scene::removeObjectFromScene removes the mechanics/render object without clearing
its local script. Objects::playAnimationGroup then warns when its mechanics
index has no entry. CharacterController destruction does persist existing scripted
animation state, and reconstruction restores it; commands issued while the
object has no controller are a separate gap. CharacterController::playGroup also
explicitly implements loop-continuation semantics for OutsideBanner.

Do not disable all dormant scripts, blindly retain every offscreen banner mesh,
or treat hiding the warning as completed animation support. Verify the specific
dormancy path and preserve script side effects, animation requests and restoration
before accepting a fix. This is independent of the terrain blend admission issue.

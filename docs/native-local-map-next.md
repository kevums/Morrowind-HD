# Native local-map producer: remaining integration

WP1360's CLOSED capture establishes global-map visibility. The same UI trace
still finds image-less 128x128 local-map textures and a 512x1024 actor preview.
These are distinct from the repaired global overlay. Attaching an empty image
would not supply the missing scene pixels.

The engine's `LocalMapRenderToTexture` in `apps/openmw/mwrender/localmap.cpp`
inherits `SceneUtil::RTTNode`. `LocalMap::setupRenderToTexture` retains its
color texture in the map segment. `setDefaults` creates an orthographic,
absolute-reference PRE_RENDER camera with a color/depth/stencil clear and
scene/terrain/object/static/simple-water masks. It disables fog/shadows and
supplies map lighting. The update callback marks the RTT inactive after its
single scheduled update; cleanup removes it. A native producer therefore must
publish actual completed pixels before the RTT is retired, or explicitly
retain/retry pending work.

The native world callback already has the concrete RenderStage and camera,
and the extractor uses that stage's viewport. `NativeWorldFrameGraph` has
shadow producer/consumer hooks, but no general color target/publication hook.
`RsxRenderDevice` owns allocation, clears and surface restoration. Its existing
`beginDepthSurfaceOverride` is for first-person depth: stereo requires the
exact eye color surface and dimensions. It must not be repurposed as if it
were a general stereo-safe offscreen color API.

A bounded native color target should identify the exact local-map texture,
render the existing culled scene into its own color/depth surface, synchronize
completion, publish RGBA pixels to the retained OSG image, and restore the
main surface. This is a proposed next implementation, not completed work.
Avoid recurring full-frame readbacks. Validate background orientation,
terrain/building/water coverage, alpha/depth, resource lifetime and mono/stereo
surface isolation. A later extension can handle the actor preview.

Global exploration also needs explicit retry/publication ordering:
`GlobalMap::exploreCell` currently requests a cell update once. WP1360 preserves
existing pixels when that local texture is image-less but does not queue it.
When a native local image becomes ready, that exploration update must be
resubmitted; otherwise the global base works but new explored detail is lost.
Preserve the tested save-image crop/filter/alpha-mask compositor and full
954x864 overlay dimensions while adding this lifecycle.

Integration details from the WP1363 waiting window (source inspection only):

* `RTTNode::getViewDependentData` calls `setDefaults` before creating missing
  color/depth attachments. Register the exact camera and final color texture
  after `getColorTexture(nullptr)` returns, or provide the attachment explicitly.
  Do not infer a local-map target from an orthographic matrix or its dimensions;
  shadows and other previews also use offscreen cameras.
* Give completion ownership to the whole camera stage. A target with no visible
  geometry must still publish its cleared background. Clearing/readback around
  each native bin would erase earlier bins and fail empty cells. Retire the RTT
  only after successful publication; retain or explicitly fail pending work.
* The current backend's depth override rejects non-WorldLit packets, and stereo
  routes WorldLit and terrain packets to both eyes. Local maps need explicit
  offscreen routing that accepts their scene/terrain/simple-water draws once,
  disables shadow handoff, and restores the previously active surface/state.
* `LegacyGlRsxCommandSink::clear` suppresses clears after native world draws.
  The producer must own its target clear explicitly and verify that later
  legacy camera clears cannot erase either the main scene or another map.
* A map image can be read back once per segment generation. The animated actor
  preview should eventually use a native texture consumer, avoiding a full
  CPU readback and re-upload every menu frame.

These observations do not change WP1362's tested hardware image. The native
producer, deferred exploration queue, and their integration remain pending.

WP1364 follow-up: the producer now exists, but its second runtime is not
accepted; see `docs/wp1364-local-map.md`. A source inspection during the v5
build confirmed that `MapWindow::cellExplored` calls `cleanupCameras()` and
then `exploreCell()` once. `MapWindow::onFrame` currently calls only its local
map and drag/drop base updates, so putting deferred work solely inside
`cleanupCameras()` would not guarantee timely publication. Add an explicit
update route that runs while playing as well as while the map is open. Queue
entries should identify the destination cell and source generation, retire on
successful copy/terminal producer failure/source expiration, and be cancelled
by clear/load so stale tiles cannot overwrite a different saved game. Keep the
existing CPU compositor authoritative; no per-frame full-map readback.

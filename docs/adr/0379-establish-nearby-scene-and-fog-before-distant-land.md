# ADR 0379: Establish nearby rendering and fog before distant land

- Date: 2026-09-04
- Status: Runtime smoke fixture accepted; visual and frame-cost baseline pending
- Work package: WP1297

The owner requests working nearby objects before efficient distant land and
accepts an original-Xbox-style short draw distance with fog to protect frame
time. Make this the next acceptance boundary. Retain the full final requirements,
but do not continue distant-load optimizations while nearby rendering remains
unverified.

Derive a local fixture from WP1296 without rebuilding its executable. Change
only `settings.cfg`: 4096 camera viewing distance, no distant terrain, object
paging or groundcover, and standard linear weather fog. Explicitly select mono
720p and Balanced quality in the saved pre-game record, then restore its original
bytes. Reuse all three masters/archives and the existing save and owner-content
junction. The stage verifies its base and all 408 resulting payload hashes.

Source inspection shows that the camera far plane follows viewing distance,
far-plane culling is enabled, and automatic near/far recomputation is disabled.
Standard weather fog normally ends at that distance; zero fog density disables
land fog. The native world/terrain shader path receives fog parameters. Turning
off distant terrain selects TerrainGrid and may increase local terrain detail;
it is not sufficient evidence that fewer triangles are submitted.

The 319.108-second run passes its independent nearby runtime checks. All three
masters and archives load, 94 exterior updates span 188.33726 seconds, logged
available memory never falls below 22,585,344 bytes, and neither allocation nor
emulator faults occur. Object paging does not announce construction or chunks.
The original pre-game record and all payload hashes pass restoration checks.
The generic runner still fails its missing session-summary condition; that
outcome is retained separately from the successful nearby runtime boundary.

This does not accept a rendering/performance baseline. The image captures the
dark cabin HUD before exterior entry, and all 32 phase samples precede exterior
loading. The first environment callback reports 36 base and 71 blend submissions
without identifying the view or pass. It may describe offscreen/map work and
must not be treated as a complete main-view frame. The log also contains 17,644
missing animation-target warnings. Ordinary dynamic leaves are still rejected
by the native extraction bridge, except for specifically tagged TES3MP leaves;
investigate which gameplay renderables are affected and their update handling.

Next capture the ready exterior with frame/camera/render-target/eye/pass identity,
count actual submissions and rejections, and verify nearby content visibly.
Use shared-mesh and material-pass identities carefully when detecting duplicates.
Then add a populated settlement and validate required stereo modes. Only restore
distant land after nearby correctness and frame-cost gates pass.

WP1296's ObjectPaging worker freeze remains unresolved. Several fixture settings
changed here, so this pass does not isolate its cause. No hardware FPS claim,
installable package or physical rolling-baseline promotion follows this check.

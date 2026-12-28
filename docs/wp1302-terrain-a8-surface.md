# WP1302: Isolate the display surface on the dark-terrain executable

WP1301 submits the expected terrain layers after its initial partial frame,
but the captured terrain is dark. Before adding another shader or texture
diagnostic build, the existing surface selector permits a narrower test on the
same executable.

ADRs 0199–0203 record a previous source-alpha blend no-op on X8 and an A8 blend
matching the expected equation within one 8-bit level. ADRs 0204–0213 preserve
intermittent ordinary-A8 scanline corruption and reject premature promotion.
Those historical results support this experiment, not an assumption that A8
is now correct or stable. The current compiled terrain shader assigns distinct
samplers 0/1 and exports alpha; terrain vertex alpha starts at 255 in the source.
Actual sampling/output still require runtime evidence.

The new stage is a verified copy of WP1301 with only
USRDIR/openmw/wp1025-main-display-a8.enabled added. All 409 control payloads are
unchanged, the owner's content remains shared, and the candidate has 410 verified
payloads. EBOOT is still
030568d046e0ad3a8b5d7d11621cfc4d6a228652edc96d5061569956dc5585dd.
There is no source, shader, texture, save, settings, camera-distance or decoder
change. Weather is still uncontrolled across runs, so this is not an FPS A/B.

The selector changes only main-display surfaces in RsxRenderDevice. The mono
fixture bypasses the stereo eye surface bindings; this test does not establish
A8 operation for eye targets or every offscreen surface. No new image is built.
The wrapper captures and restores the existing A8 marker in addition to the
standard runner's record and readback restoration.

Stage entry: scripts/stage-terrain-a8-surface-rpcs3-wp1302.ps1.
Run entry: scripts/run-terrain-a8-surface-rpcs3-wp1302.ps1.
Stage: artifacts/diagnostics/wp1302-terrain-a8-surface-rpcs3-v1.
Runtime session 22940 finished; evidence:
reports/runtime/wp1302-terrain-a8-surface-rpcs3-0001.

A8 activation is confirmed by the short console marker and detailed file marker.
The first analyzer erroneously required identical markers, contrary to the
pinned source. Its original result remains unchanged; schema 2 and the separate
wp1302-terrain-surface-result-v2.json correct that contract. Three tests pass,
including the actual runtime marker pair and malformed/duplicate marker cases.

The terrain remains dark in capture 265 despite ten weighted bases and 21 later
layers at capture time. All 34 general checks pass without faults; minimum free
is 22,454,272 bytes. The first main sample is still incomplete, so the four strict
weighted checks remain failed. No obvious scanline corruption is present in this
image; the historical intermittent A8 corruption is not ruled out.

The base runner passed, with session_finished=false and session_ready=false
preserved as distinct fields. All candidate/control payloads verify, and original
A8 trace absence and INPUTCFG were restored. A8 main-display selection alone did
not resolve dark terrain. This is not per-draw GPU-state proof or an FPS A/B.
See reports/renderer/wp1302-terrain-a8-surface.json and ADR 0384.

# WP1298 nearby render diagnostic

This is an opt-in measurement/capture change to the WP1296 executable used by
the WP1297 nearby fixture. It does not change draw admission or fix rendering.
Enable it only with `wp1298-nearby-render-census.enabled` in the installed
`USRDIR/openmw` directory. Keep the same full-GOTY registration, save, 4096
view distance, disabled distant terrain/object paging, Balanced quality and
mono 720p during its first comparison.

`NearbyRenderDiagnostic` coordinates the RSX frame and OSG callback. It counts
a frame only after a perspective camera targeting the default framebuffer
submits terrain in an active game frame. Repeated callbacks or stereo eyes in
the same frame do not advance readiness twice. A screenshot is requested after
eight such frames, on a frame that also submitted terrain. The readback buffer
is allocated at capture time if the first cabin capture already released it.

`OsgNearbyRenderCensus` observes the real native-resource submission counter
before and after forwarding each resolved draw. It preserves forwarding order,
return values and rejection forwarding. It records camera, OSG stage, requested
render target, render order, viewport, frame, projection near/far, per-eye
extraction counts, submitted terrain/water/sky/other draws, source elements and
derived source triangles, uploads, and rejection reasons. Source triangle counts
include degenerate strip/fan triangles and are not a GPU rasterization count.

The census prints at most 96 pass rows and stops after the first 16 main-terrain
frames. Counts of repeated fingerprints only flag possible repeats within a
callback. They do not prove redundant drawing, count unique placed objects across
passes, or authorize dropping shared geometry/material passes. The sampler has
diagnostic CPU cost; callback time is not uninstrumented frame time or PS3 FPS.
World-bridge submissions also do not include the entire UI/composition workload.

The requested camera target is an OSG source property, not proof of which RSX
surface was physically bound. Local-map cameras explicitly use orthographic
projection, PRE_RENDER and FRAME_BUFFER_OBJECT (enum 0); the default framebuffer
is enum 3 in the pinned OSG headers. Use the census to locate unexpected passes,
then inspect their actual native target binding before changing behavior.

The runtime runner reuses WP1297 with explicit image/work-package arguments and
`-DiagnosticCensus`. It preserves the pre-game record and backs up/restores the
two new guest trace files. The analyzer preserves the inherited result and writes
a separate output. Its census gate requires reconciled submission categories,
successful callbacks, a capture matching a main perspective/default-target
terrain pass, a camera far plane near 4096, and the late PPM file. An image still
requires direct review; capture existence alone is not visual correctness.

Expected new guest files:

- `/dev_hdd0/tmp/openmw_ps3_wp1298_nearby_readback.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1298_nearby_frame.ppm`

Host policy tests cover disabled/inactive capture, orthographic/offscreen
rejection, zero submissions, stereo eyes counted once, eight-frame readiness,
capture on the current terrain frame, single capture, and reset. Fourteen Python
audit checks pass, and all 26 original WP1297 checks retain their prior result.
PPU link and packaging pass, as do 13 restoration checks and 409 staged payload
hashes. Runtime `wp1298-nearby-render-census-rpcs3-0001` passes the 26 nearby
smoke checks but fails the capture gate: the real primary `SceneCam` uses an
intermediate FBO, so the default-target requirement is incorrect. No late image
was written. Keep this evidence failed; correct camera identity in the next build.

The run separates two orthographic 128x128 offscreen callbacks from 94 main
SceneCam callbacks. The earlier 36 base + 71 blend count belongs to each
offscreen pass. The main camera has far=4096, 24–27 actual submissions, 10 terrain
base, zero blend, 1 water, 3 sky, and 10–13 other draws. Each main callback rejects
21 extra texture unit leaves, 1 unsupported drawable and 2 unsupported callbacks.
Those require specific geometry/state diagnosis. The offscreen passes occur on
one transition frame; their existence does not prove recurring redundant work.
One repeated fingerprint per main callback also remains inconclusive.

The failed readiness condition leaves observation active even after logging
reaches 96 rows. Bound observation independently in the next diagnostic.
See `reports/renderer/wp1298-nearby-render-census.json` and ADR 0380 for identities,
measurements and preserved acceptance failures.

Additional source findings: the repeated animation warnings originate from a
missing mechanics object entry (`MWMechanics::Objects::mIndex`), not a missing
animation group in a loaded model. Determine how dormant references interact
with scripts and animation ownership before changing this behavior. RigGeometry
pushes its internal double-buffered osg::Geometry into the cull visitor, and the
native resource cache checks array modified counts. The generic dynamic-leaf
guard therefore does not by itself prove that every skinned actor is rejected;
runtime rejection and visible animation evidence are still necessary.

# 0380: Identify nearby rejections before distant land

Date: 2026-09-04

Status: Accepted investigation direction; WP1298 capture diagnostic failed.

The owner prioritizes nearby rendering and accepts short distance with real
culling and fog. WP1298 keeps the WP1297 full-GOTY, Balanced, mono 720p fixture
and records native submission results without altering admission.

The first terrain counts previously treated as possible main-view work are two
orthographic 128x128 offscreen passes. The main SceneCam instead submits 24–27
draws, rejects 21 extra texture unit leaves and renders no terrain blend draws
per sampled callback. Two unsupported bin callbacks and one unsupported drawable
also recur. Trace their state before changing texture or drawable acceptance.

The diagnostic capture gate mistakenly requires a default framebuffer. OpenMW
sets the primary SceneCam to FRAME_BUFFER_OBJECT in PostProcessor construction,
so no late screenshot is written despite terrain submissions. Fix readiness by
primary scene-camera identity and perspective, independently of intermediate
target type. Keep unrelated cameras excluded and bound observation even if
readiness never occurs. Preserve the failed runtime and analyzer result.

The nearby smoke checks pass with no allocation or emulator faults. This does
not establish visual correctness or target FPS. Do not promote this executable
or resume distant-land optimization yet. See the WP1298 renderer report for
exact image/evidence hashes and remaining questions.

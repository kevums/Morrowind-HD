# 0381: Capture the primary scene before fixing terrain material routing

Date: 2026-09-04

Status: Primary capture verified; nearby rendering still incomplete.

WP1299 correctly identifies OpenMW's primary intermediate SceneCam and captures
the presented frame after eight terrain frames. Its 34 nearby/capture checks pass,
with no memory/emulator fault and all 409 staged payloads verified after runtime.
The image visibly contains coast terrain/rock, water, wooden platform/railings,
sky and fixed HUD. All 21 terrain blend leaves still fail admission, and the image
has abrupt angular material transitions. This is not an accepted nearby baseline.

The separately bounded rejection details were consumed in the cabin. Require
main-terrain readiness before collecting those details. Preserve the known result;
do not claim that cabin texture bindings directly describe exterior terrain.

The real host extractor reproduces the strict terrain blend texture-mask failure
when the view's opaque-depth attribute occupies unit 15. The pinned source binds
that global texture at the scene root. Next publish explicit unit metadata and
route it separately from the two material samplers, retaining rejection of unknown
extra material inputs. Validate with the actual extractor and another main-view
runtime capture. Required transparent/first-person callback behavior, animation,
populated settlement and whole-frame performance remain afterward.

Weather was not held fixed: the fog start differs from WP1298 with identical
config/save. Keep that limitation in any comparison. The generic final session
summary gate also remains failed separately from the passing nearby capture gate.

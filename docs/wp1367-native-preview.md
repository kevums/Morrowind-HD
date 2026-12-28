# WP1367: native character previews

The latest delivered hardware update remains WP1366 v2.41. This work adds the
missing character-preview producer/consumer used by inventory and race
selection. It does not establish full New Game completion or hardware FPS.

## Implementation

The existing UI bridge substitutes an opaque black pixel for textures without
a CPU image. Explicit preview metadata now associates the OSG texture with a
native owner. The UI resolves a borrowed GPU handle each frame, preserves
premultiplied alpha, and reverses texture V for RSX surface storage. Its geometry
cache includes that V convention; ordinary CPU-backed UI textures keep their
existing behavior. No preview image is read back to CPU memory.

CharacterPreview's camera owns a transparent native color/depth target. Its
pre/post callbacks bracket the existing fenced offscreen surface scope, restore
scene state, and keep preview geometry out of the main-camera clear count.
Failure discards the camera's draws without submitting them to the main surface.
Separate preview alpha/additive factors are admitted only while that camera
owns an active native target. Ordinary world transparency keeps its contract.

Persistent storage has four slots and an 8 MiB total color/depth budget. Live
owners are never evicted. Frame references protect borrowed textures until
deferred stereo UI is submitted; expired storage is freed on the render thread
after GPU completion. DrawOnce stops updating a completed preview. Explicit
redraw resumes it, and target failures have three attempts per redraw or new
backend generation. Masked previews still depend on ordinary UI redraw to
resume after a complete device replacement; that transition needs runtime work.

Viewport/scissor packets retain GL-origin coordinates. Existing RSX submission
already converts their Y coordinates using the offscreen frame height. The
first proposed extra conversion was redundant and was removed before native
candidate compilation. Only the UI texture V needs reversal.

## Host evidence

- `wp1367-preview-consumer-host-v4`: actual MyGUI bridge and resource lowering,
  real OSG/MyGUI libraries, ASan/UBSan, 571 hashed inputs/outputs. Reproduces the
  old black fallback; checks borrowed handles, UV cache changes, premultiplied
  alpha, ordinary images, invalid ownership and texture lifetime.
- `wp1367-preview-lifecycle-host-v2`: actual OSG camera callbacks and production
  storage pool, ASan/UBSan, 429 hashed files. Checks bounded retries, replacement
  backend rejection, cropped bounds, persistent storage, both budgets, deferred
  ownership, fenced reclamation and partial allocation cleanup.
- `wp1367-preview-draw-once-host-v1`: exact candidate engine callback body with
  real OSG, ASan/UBSan, 428 hashed files. Checks completed previews stop updating,
  explicit redraw, three failed attempts and restoration of the frame stamp.
- `wp1367-preview-blend-host-v2`: actual control/candidate render-leaf extractor,
  real OSG, ASan/UBSan, 679 hashed files. Control rejects separate preview alpha;
  candidate accepts the exact alpha/additive contracts only for active preview
  ownership. Invalid equations, inactive/foreign targets and ordinary world
  blending are checked.

All four results explicitly report `gpu_rendered=false`. The lifecycle v1
extra-coordinate-conversion contract is superseded by v2. The blend v1 fixture
failed because removing an OSG BlendEquation also removed GL_BLEND; v2 restores
that mode and retains the earlier failure log. Consumer v1-v3 failed in test
setup (override signature, missing MyGUI library, then an include directory).

## Native integration

Source-v3 contains nine transformed files and six helper snapshots over the
audited WP1366 native identity
`51818b36177ff374aa0a249534b7e8c7dea226d04e93a3061185e2f8fa51f5a1`.
ROOT remains the older production baseline between transactional builds.
Always build the recorded isolated candidates, not an unmodified ROOT checkout.

Native objects-v1 reproduced all sixteen affected controls and restored every
input. Its first candidate stopped because the build wrapper moved the engine
source outside its relative include directory. The wrapper now compiles engine
and platform candidates at their transactionally overlaid logical paths. The UI
source previously compiled from WP1361 is redirected to its overlaid ROOT path.

Native objects-v2 compiled all sixteen candidates, reusing the verified
controls. Its final input check reported one accounting mismatch: the newly
included shader catalog was recorded using its temporary WP1364 applied hash,
then compared against restored ROOT. The original failure report is preserved.
`compiler-result-reviewed.json` independently checks all control/candidate
dependencies and 4,246 input/output identities. ROOT matches its original host
hash; the immutable applied catalog matches every compiled dependency. No binary
changed. Use `compile_preview_native_v2_wp1367.py` for subsequent compilations;
it records temporary dependency paths separately and rejects conflicting input
identities. Its syntax is checked; it has not itself rebuilt a candidate yet.

Nativepack-v1 link, SELF generation and the independent audit PASS: 4,256
hashed files, 16 rebuilt/23 retained components, 585 imports and zero savres
branches. Original inputs are restored. The native identity is
`ba8fe22fb241ff186418979d398ccca2b0b2e38121cfe12ee0fea378a07bf319`;
EBOOT SHA-256 is
`0c924fcad0e05ffc811e7dc30c176c647a8cf5f0ca99a682317b80ea8e0e7357`.
Evidence: `reports/renderer/wp1367-preview-native-audit-v1.json` and
`artifacts/diagnostics/wp1367-preview-nativepack-v1/candidate-identity.json`.
No emulator ran. Shared lease is released, MAG was notified, and no heavy build
or runtime reservation remains. Visible runtime evidence and a new hardware
package remain pending.

Failed consumer host-v1/v2/v3 and blend host-v1 outputs remain on disk. An
attempt to remove these generated directories was rejected by automatic
approval review with only "blocked by policy"; the command did not run. Do not
claim cleanup completed. All accepted artifacts and failure logs are retained.

The loaded-game map/fog/rendering choices from v2.41 remain the baseline.
Unknown character shader permutations must be observed and verified before
admission. Complete ship/deck/race/class/birthsign/review progression, hardware
preview performance, map persistence and stereo remain open.

## First runtime failure and correction

The nativepack-v1 inventory run is CLOSED after 133.283 seconds. All 411
payloads and six owner files are unchanged; input/configuration restored and
the shared lease released. Its single pre-menu capture passed the native pixel
hash check, was converted losslessly and viewed: buildings, ground, two NPCs
and minimap are visible. Inventory opening then terminates with MyGUI
`Native UI packet rejected with status 8 backend reason 0`. No inventory or
post-menu frame exists, and runtime acceptance is false. Evidence is retained
in `reports/runtime/wp1367-preview-rpcs3-0001` and the matching assessment,
log and failure reviews under `reports/renderer`.

The independent CharacterPreview scene was never routed to the native world
bin. The CLOSED log instead reports legacy `glDrawElements` rejection; preview
publication fails on all bounded attempts. The UI consumer incorrectly treats
that unavailable optional texture as fatal. Source-v4 routes the persistent
preview group (the camera state is replaced by `apply()`) and skips an
unpublished valid preview without uploading geometry/texture or drawing a
placeholder. Invalid ownership/backend/texture dimensions still reject.

`prepare_preview_recovery_wp1367.py` creates this next candidate without changing
the pinned initial preparers or helpers. Consumer-host-v5 passes with the real
OSG/MyGUI bridge and ASan/UBSan, covering the nonfatal pending case, publication,
ordinary textures, borrowed lifetime and UV caching; no GPU rendering is claimed.
Native objects-v3 uses the corrected compiler wrapper: all sixteen controls and
fourteen unchanged candidates are verified and reused, only characterpreview
and OsgMyGuiBridge recompile, and all original inputs restore unchanged.
Nativepack-v2 links/finalizes and passes its 4,261-file independent audit,
585 imports and zero savres branches. Identity
`690cf6ff02239812a37886ff6c328c64ef83a63881e789ec54f6268a4e713efc`;
EBOOT `3f84ba8fbdca1ae3ea616c18cd2f3e0cbc2c37cea929d9a9e7ed175c892f47e3`.

Runtime-0002 is CLOSED after 319.363 seconds, surviving the full observation
with zero fatal/ENOMEM lines. All 411+6 files audit and input/configuration
restore; the shared lease is released. The three native frames passed pixel
hash checks, were converted losslessly and viewed: inventory opens, then
closes back to the textured nearby world, but its character pane is empty.
The scoped open/close recovery passes; preview rendering fails. Menu UI
submission median is 12.112 ms in RPCS3's static interpreter, not PS3 FPS.
Local tiles still publish. The inherited generic session gate remains false.

The newly routed preview now reports unsupported program
`f600ac390d34c385cb01bfd47a5c442188a26c3905aaad9587b458585ceb7737`.
Four byte-counted stages (36,731 bytes) were extracted from the CLOSED trace.
`inspect_preview_shader_wp1367.py` verifies every stage against the earlier
certified `99b24394...` WorldLit source: all raw bytes are identical. Adding
only `FORCE_OPAQUE 1` to fragment stage 1 reconstructs the exact observed
preview hash. This changes surviving output alpha to one, after alpha testing;
RGB is unchanged, and soft-particle/normal-MRT branches remain disabled.
Therefore an unchanged WorldLit alias is insufficient. No alias is added.
Next: represent forced output alpha in the native fragment path and its cache
identity, prove ordinary alpha/alpha-test behavior, rebuild and repeat the
visible preview check. See `reports/renderer/wp1367-preview-shader-proof-v1.json`.
No emulator/build/helper remains active and no WP1367 hardware update is promoted.

# WP1368: native forced-alpha character previews

WP1367 runtime-0002 survived inventory open/close but left the character pane
empty. Its exact rejected program was
`f600ac390d34c385cb01bfd47a5c442188a26c3905aaad9587b458585ceb7737`.
The CLOSED shader proof reconstructs it from certified WorldLit by adding
`FORCE_OPAQUE=1` to fragment stage 1. Surviving fragments must write alpha one
after the original alpha test; admitting it as an ordinary WorldLit alias
would lose that behavior.

## Implementation

`build_opaque_preview_shader_wp1368.py` reproduces the existing world fragment
binary byte-for-byte using the pinned Cg toolchain, then builds a separate
fragment program with the final alpha assignment. Both have 75 instructions
and the same reflected input, output, sampler and constant interface. The
ordinary world shader source and binary remain unchanged.

`prepare_opaque_preview_wp1368.py` prepares eight files over audited WP1367
nativepack-v2. The finite shader sink recognizes only the proven exact shader
identity and sets a trusted `forceOpaque` flag. It rejects an upstream caller
that supplies that flag. The resource sink carries it into the native packet
and rejects it for programs other than WorldLit. Fragment cache identity
includes the flag.

The RSX backend embeds the generated fragment binary in its own translation
unit. It selects the appropriate immutable instruction template, resolves
constant descriptors against that program, and restores the original template
when a reused slot returns to ordinary drawing. The existing retirement epochs
and variant limits remain. Each slot accommodates the larger of the two
programs, and ordinary draws retain their cached constant descriptors.

The WP1367 preview pool, DrawOnce policy, native camera routing, borrowed UI
texture lifetime, alpha blending and V reversal are retained. Completed
previews can stop redrawing; visible runtime evidence must establish that the
new program actually completes them. This is also needed by race selection.

## Host evidence

`artifacts/diagnostics/wp1368-opaque-preview-host-v2/result.json` passes with
756 hashed files and ASan/UBSan. It compiles the actual finite shader sink,
resource sink and OSG program mapper with real OSG state and a recording native
backend. The control reproduces the observed rejection. The candidate verifies
exact inherited-define mapping, packet propagation, preserved alpha testing,
distinct fragment cache keys, ordinary state after define removal, rejection of
forged flags and unreviewed changes in all four stages, and resident resource
reuse. It explicitly does not claim GPU rendering.

Host-v1 stopped at link because the focused harness omitted the renderer's
matrix hash functions. Host-v2 includes their actual implementation in
OsgRenderLeafBridge. The failed outputs are retained. A preliminary path
normalization failure occurred before creating host-v1.

## Native build and acceptance

Native objects-v1 compiled all 18 affected candidates, verified all 18 controls
(16 reused after dependency and command verification), and restored every
original input. Link, SELF generation and the independent 4,473-file audit pass:
18 selected rebuilt components, 21 retained, 585 imports, zero savres branches.
The initial finalizer wrapper stopped before execution because of CRLF line
endings; the unpinned wrapper was corrected to LF and the same linked ELF
finalized successfully. ROOT remains the older baseline.

Nativepack-v1 identity is
`fbee10bc0782cbae64eb3a794517617c77cf4be191f3d380aa7658f9be03448b`;
EBOOT is `8b1849ae98150668047dc416cbe35b653a32acaa6e95e5b0da22d8c1e7cccfa3`.

## CLOSED runtime failure and UI correction

Runtime `wp1368-opaque-preview-rpcs3-0001` is CLOSED after 143.891 seconds.
All 411 payloads and six owner files audit unchanged; input/configuration
restore, helper/profile removal and lease release pass. The shader now maps:
two preview captures publish on attempt 1, with no preview shader rejection.
Local maps also publish. The single pixel-hash-verified, lossless image was
viewed and retains the textured nearby world, two NPCs, smoke and minimap.

Opening inventory then throws MyGUI status 13 / backend ResourceMissing (8).
The actual RSX `submitUi` resource gate still requires `textureResource->owned`.
Registered preview textures deliberately have `owned=false`, so the UI rejects
the successfully published target. This run fails; no inventory image, menu
recovery or visual preview acceptance follows from publication alone.

`prepare_preview_ui_recovery_wp1368.py` produces source-v2 with one further
change in RsxNativeWorldBackend.cpp. Borrowed UI sampling requires a live frame
entry matching the handle and Preview role, non-depth texture and FixedUi
resource class. Ordinary owned textures retain their admission, and borrowed
storage keeps its owner. No shader, lifetime or allocation policy changes.

`wp1368-preview-ui-gate-host-v1` passes with ASan/UBSan and 781 hashed files.
It compiles the exact resource/packet-validation prefix of submitUi plus the
actual handle encode/decode, geometry and texture lookups. The old gate exactly
matches the failed runtime source. The candidate accepts a registered preview;
stale generation, expired resource, missing geometry, unregistered handle,
shadow/depth/world resources, inactive frame and invalid packets remain rejected.
It includes the unchanged finite/resource pipeline evidence above and explicitly
does not claim GPU commands.

## Successful repeat

Nativepack-v2 compiles the corrected backend and reuses 17 verified candidate
objects. Link/SELF and the 4,510-file independent audit pass, with 18 selected
components, 21 retained, 585 imports, zero savres and all originals restored.
Identity: `1e2a5ebe29f9c87a4fb5613657d941521d5af089a92f020398627e1cf9679ea1`.
EBOOT: `c73df31281ac672cae9f290b5ac61ac5c0ff0b172a7c2df4f2da0cd736224e7e`.

Runtime `wp1368-opaque-preview-rpcs3-0002` is CLOSED after 316.375 seconds.
Every scoped log check passes. There are three successful first-attempt preview
publications over 256 engine samples, no shader/UI/fatal/ENOMEM failures, and
local maps still publish. The inherited generic session gate remains false.
All 411 payloads and six owner files audit unchanged; input/configuration and
helper/profile state restore, and the shared lease releases.

All three native captures were pixel-hash verified and converted losslessly
before viewing. The inventory panel now displays an upright textured character,
clothes and the equipped iron dagger, with the darkened world visible around
the model. Items, labels and gamepad prompts remain. Closing inventory returns
to textured nearby buildings, terrain, NPC activity, smoke and HUD/minimap.
This accepts mono inventory preview rendering and open/close recovery.

The scheduled menu's UI-submit median is 17.136 ms in the static PPU interpreter.
It is not a physical PS3 FPS measurement or a controlled comparison against the
empty-preview run. Race selection, other redraw triggers, stereo previews,
full ordinary New Game and hardware menu performance still require validation.
Evidence is in the `wp1368-opaque-preview-*-v2.json` assessment, log review,
native audit and visual review reports. No build/runtime/helper is active.

Latest delivered hardware remains WP1366 v2.41. No WP1368 hardware package is
promoted. Full ordinary New Game progression, race selection and physical PS3
menu performance remain unaccepted. The overall goal remains active.

# WP1404 stereo composition runtime checks

WP1404 tests the sealed WP1403 executable without controller commands. It does
not change native code or promote a hardware package. The WP1402 v2.49 loader
diagnostic remains the delivered update for the New Game freeze.

The candidate EBOOT SHA-256 is
`036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66`.
See [the native change and audit](wp1403-composition-order.md).

## First observation: valid interior evidence, failed outdoor capture

`reports/runtime/wp1404-composition-frame-packed-0001` is closed after
604.365 seconds. Session 36500 exited 1. All four owned processes stopped, and
an independent exclusive lease probe succeeded with the shared lock retained.
No guest logs, memory or native captures were read during observation.

The [original assessment](../reports/input/wp1404-frame-packed-review-v1.json)
remains **failed**. All restoration, payload, owner-content and runtime checks
passed, but none of the four requested terrain-triggered captures appeared.
The actual saved cell is **Unknown Shipwreck, Cabin**. Earlier outdoor fixtures
also supplied a startup script through the user configuration, placing that
saved character in Seyda Neen. The first WP1404 fixture omitted this script and
its configuration. Describing the saved file itself as an exterior save was
incorrect. The engine loaded the cabin successfully and continued rendering.

The first-frame GPU trace reaches `flip_complete`, with command and backend
labels both 3132. Both 1280x720 eye targets and the 1280x1470 surface are logged.
There are no fatal, ENOMEM or checked UI submission errors. The first interior
load trace reaches `interior_scope_exit`. This is saved-game loading, not the
physical console's New Game ship path.

The baseline's ordinary world capture was recovered **after closure**, before
any subsequent emulator launch, into the evidence directory's
`supplemental-interior-capture`. Its native marker agrees with the closed TTY,
its FNV and byte count verify, and its lossless PNG was inspected. It shows the
cabin door, tooltip, crosshair and HUD in both eyes, with a black 30-row gap.
This supplemental image does not substitute for the four missing outdoor
captures or change the failed original assessment. No correctness claim about
stereo depth follows from this one image.

The first fixture's inherited result metadata includes stale base configuration,
save-inclusion and executable-identity descriptions. Its authoritative 401-file
manifest and measured EBOOT/configuration bytes are correct. The corrected
fixture uses explicit metadata instead of inheriting those fields.

## Corrected outdoor fixture

`tools/prepare_composition_runtime_v2_wp1404.py` preserves the first attempt and
derives a second 402-file fixture. It changes only the user configuration and
adds the exact, previously used eight-line Seyda Neen startup script. The script
sets the scene, weather, time, NPC position and equipped dagger. It operates on
the isolated test save and is excluded from hardware packages. No controller,
menu or live UI interaction is involved.

The candidate executable, game settings, owner data and private capture keys
remain the same. Immutable payloads are hard linked; the live runner copies
mutable configurations and the save. The updated runner verifies the exact
startup script before launch, requires Seyda Neen to load, and also preserves
the baseline's ordinary world capture files around the test. All four original
outdoor capture requirements remain in place.

The corrected assessor also freezes its imported parsing helpers, reconstructs
the tool derivations, and retains the independent process/lease closure gate.
The inherited generic session gate remains reported separately.

## Completed outdoor result

`reports/runtime/wp1404-composition-frame-packed-0002` is closed after
604.885 seconds. Session 9978 exited 0. All owned processes stopped and an
independent exclusive lease probe passed, retaining the shared lock. This run
used profile 2, depth step 10, the static PPU interpreter, hidden rendering and
a neutral controller. No guest logs or native frames were inspected while it
was running.

The [closed assessment](../reports/input/wp1404-frame-packed-review-v2.json)
passes all **49 scoped checks**. It verifies all 402 payloads, six owner master
and archive files, restored configurations, removed temporary input/profile
and title state, and restored diagnostic capture files. Morrowind, Tribunal
and Bloodmoon masters and archives loaded. First-frame command/backend labels
both reach 3132 at `flip_complete`. The inherited generic session gate remains
false and is preserved; this scoped smoke test does not establish full gameplay.

All four native images are 1280x1470 with two nonblank 720p eye views and a black
30-row gap. Their native FNV values, byte counts and lossless PNG conversions
verify. All eight eye images contain zero initial-clear RGB (32,64,255) pixels.
The early capture at frame 187 shows objects still arriving. The later captures
at frames 227, 291 and 387 show the nearby buildings, terrain, sky, NPCs and HUD
in both eyes. NPC positions change across captures. All four images were
visually inspected after closure. Water, weapons in hand, combat, menu
interaction and the complete object set are not established by this view.

The [visual record](../reports/input/wp1404-frame-packed-visual-v1.json) and
[completion record](../reports/input/wp1404-runtime-completion-v1.json)
retain exact evidence identities. This accepts the WP1403 candidate's
frame-packed saved-world composition smoke test in RPCS3. No new native build,
hardware package or production baseline promotion occurred.

Next, use the same corrected fixture and candidate for a separate profile-3
frame-sequential observation. Keep the user-stopped WP1401 UI test stopped.
The user's WP1402 hardware loader trace remains the next evidence needed to
localize the New Game ship freeze; do not request the already received WP1400
logs again.

Physical PS3 startup/freezes, frame-sequential eye alternation, full gameplay,
Move operation and target frame rates remain unverified by these smoke tests.

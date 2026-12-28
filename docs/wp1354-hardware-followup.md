# WP1354: ordinary New Game and UI follow-up

The owner reports that WP1353 runs well on PS3 after loading a save, while
opening a menu slows it down, the map displays incorrectly, and the ordinary
New Game path needs to work. This is qualitative physical-hardware feedback;
there is no measured frame rate, map photo, precise failing chargen step or
controller-timeout result yet. Preserve WP1350 game code and the delivered
WP1353 package while investigating these three issues.

The project drive was unavailable during three checks on September 19. It is
accessible again, with HEAD still at `2c2868cd` and the owner's existing WP1182
runner edits untouched.

Source inspection identifies a local-map transport gap: `LocalMap` creates
offscreen color textures through `SceneUtil::RTTNode`, without CPU images.
`OsgMyGuiBridge::ensureTexture` substitutes `DummyBlack` when an OSG texture has
no image. The legacy `glReadPixels` and `glGetTexImage` boundaries also reject
readback and require the native path. Existing diagnostic orthographic guards
are not a map producer; a native color target and its texture publication to
MyGUI are needed.
This explains a missing local-map image at the source-contract level; the
owner's exact visual failure still requires verification. The global overlay
also has dimensions but no attached image; its existing CPU overlay is not
published to the UI texture.
Do not mark map rendering fixed by hiding the widget or disabling map passes.

The first runtime probe uses the exact WP1353 hardware EBOOT and payloads,
all three owner masters/archives, and one ordinary controller Cross press on
the settled title menu. It keeps the existing legacy-trigger isolation test,
does not inject chargen callbacks or player state, and does not enable the
old guided chargen routes. Opening the Imperial Prison Ship is a distinct
gate from finishing character creation, name entry, exiting the office and
saving/reloading. The probe must not claim those later gates.

Source work and emulator checks continue from these priorities before resuming
the previous general culling investigation. Full port requirements remain open.

## First CLOSED New Game observation

Runner 13596 / tool 62622 completes after 207.427 seconds. All 398 source
payloads and six owner files verify, input and main configuration restore,
the temporary controller profile and title junction are removed, and the
shared lease releases. MAG receives the CLOSED notice. The outer invocation
exits 0 because its script-scoped exit variable did not propagate from the
lease wrapper; the actual scoped result correctly remains false. Subsequent
invocations carry the child exit code in a shared state object.

The one external Cross event selects New Game. Logs show exactly one new-game
start, then the normal Imperial Prison Ship load about 76 seconds later. No
new-game failure, fatal error or ENOMEM is recorded, but there is no native
world-active marker before the observation ends. This is neither a complete
New Game pass nor proof of a hang; approximately 40 seconds remained after
the ship-load message. The reserved OSK container is observed, but name entry
is not. The next run extends the observation to 480 seconds with the same
hardware EBOOT and controller action.

Evidence: `reports/runtime/wp1354-hardware-new-game-rpcs3-0001`, independently
reviewed in `reports/input/wp1354-new-game-entry-v1.json`. The executed runner
and helper are retained in the closed evidence directory.

## Map transport probe

`tests/renderer/probe_mygui_map_texture_wp1354.cpp` exercises the actual
`OsgMyGuiBridge` with a recording backend and real OSG/MyGUI types. It checks
both the 128x128 local-map texture shape and the 954x864 current global-overlay
shape, first without a CPU image and then with known RGBA pixels. This is a
diagnostic of the existing transport gap, not acceptance of a map fix or of
GPU rendering. No production source is edited for the probe.

Host attempt v1 failed because the test cast away the const qualifier of
`Array::getDataPointer`. The fixture now accesses the writable array element.
Attempt v2 passes all four actual-bridge submissions: both image-less textures
become 1x1 opaque black, while attached RGBA images preserve dimensions and
alpha. `reports/renderer/wp1354-map-transport-probe.json` seals 547 inputs and
outputs, including the unchanged shipped bridge. This is a reproduced defect,
not acceptance of the dummy texture behavior.

## Extended CLOSED New Game observation and rendering limitation

Runner 26872 / tool 14632 exits 0 after 495.169 seconds with the extended
480-second window. All 35 scoped entry checks pass, while the inherited generic
base result remains false/exit 1. All 398 package payloads and six owner files
verify; configuration, input profiles, title junction and shared lease restore.
MAG receives the CLOSED notice. Evidence is
`reports/runtime/wp1354-hardware-new-game-rpcs3-0002` and the additive reviews
`reports/input/wp1354-new-game-entry-v2.json` and
`reports/input/wp1354-new-game-rendering-addendum.json`.

The ordinary New Game action loads the prison ship and opens the XMB name
keyboard. No further input is sent, so there is no accepted name or completed
chargen. The TTY unload result alone initially left cancellation unexplained;
the subsequent API review below establishes an immediate guest abort.

**The native-world marker is not proof of a visible game scene.** The first
native draw is the 128x128 orthographic map pass. Its first display capture has
only 417 nonblack pixels out of 921,600, including 106 in the upper 540 rows.
The capture is retrieved only after shutdown, matched to the CLOSED log's
pixel hash `b4e1b3afee675281`, retained as `verified-first-native-frame.ppm`
(SHA-256 `ee9b990719083c5402343f5c287c8148effca7bc900479320c8f583256901567`),
converted losslessly to PNG and visually inspected. It shows a black field,
the crosshair and a small lower-left icon. This early frame could include the
normal intro fade; it does not establish a persistent black-screen defect.
Eight later extraction samples each report one accepted snapshot and two
rejections, with no details yet sufficient to identify the rejected objects.
Neither the marker nor its weak readback `passed=1` gate establishes scene
correctness. Perspective visibility, ordinary name entry, full chargen,
office exit and saving/reloading remain open.

The next code work should publish the global overlay's CPU pixels, handle its
saved-image crop/filter/mask updates without legacy GL readback, and add the
native local-map color target. The menu frame cost still needs measurement.

## OSK cancellation identified in the CLOSED RPCS3 log

The TTY unload result alone was inconclusive. A subsequent review of the
already-CLOSED RPCS3 log establishes a guest-initiated cancellation:
`cellOskDialogLoadAsync` runs at 0:06:02.998823, followed by
`cellOskDialogAbort()` at 0:06:02.999948. The open TTY marker is at
0:06:02.999256, less than a millisecond before the abort. Unload completes at
0:06:03.288240, well before the 495-second run ends. The external controller
sent only New Game at 90 seconds; it sent no cancel input at this point.
This rules out end-of-run cleanup as the explanation. The SDL text-input/focus
lifecycle needs investigation; full character creation is not accepted.
The additional review is `reports/input/wp1354-osk-abort-review.json`.

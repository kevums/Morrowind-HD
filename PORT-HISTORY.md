# OpenMW/VR Hybrid for PlayStation 3

Morrowind HD v4.52 adds three Two Move control schemes. Locomotion uses buttons and optional wrist twist. Virtual Stick uses wand tilt. Perspective uses the tracked sphere’s position relative to the screen. [v4.52 setup, package and test results](docs/v452-dual-move-locomotion.md)

Morrowind HD v4.51 adds typeset EPUB text to the held book, Single and Double layouts, locked and free reading cameras, alphabetical Mod Config entries, and weather, character and water rendering updates. [v4.51 controls, weather checks and screenshots](docs/v451-book-pages-and-rendering.md)

Morrowind HD v4.50 updates Options and inventory input and adds the eight official plugins, six loading screens, Sitting on Chairs and the MorrowRead EPUB reader. [Update, controls and EPUB folder](docs/v450-menus-inventory-and-morrowread.md)

Morrowind HD v4.43 lets you negotiate NPC jobs by speech or text. The Windows and Mac companion remembers each player's relationships. The PS3 handles bodyguard duty, local patrols, ingredient collection, field medicine, armor repair, wagers and clothing changes. Enable jobs in **Options → PSReal → NPC actions**. [PlayStation™ Real setup and controls](docs/playstation-real.md)

The earlier v4.06 hardware-test update installs over v3.95 through v4.05. It adds a 768-unit Performance exterior range and separate Move + Nav and Two Move controls, alongside the stereo resolution, frame-rate and physics-worker settings. [v4.06 package, settings and measured frame timings](docs/current-handoff.md#v406-stereo-performance-and-move-controls)

**Authoritative baseline: wp1444-v2.71-traversal-r6**, explicitly confirmed
by the owner on 2026-09-28 as the best working version. All future development
and regression comparisons start from this exact release. Preserve its
executable, resources and earlier WP1441 UI/loading screens; the later r6-ui
merge is excluded.
See [the baseline record](docs/current-baseline.md),
[machine-readable identity](config/current-baseline.json), and
[continuation handoff](docs/current-handoff.md).

**Known hardware blocker:** frame-packed 3D prevents boot on original r6.
Use 720p 2D. Stereo, target frame rates, sustained whole-map traversal,
remaining pop-in and advanced water still require work. The full baseline
includes the owner's GOTY content and videos; see
[installation and package checks](docs/wp1444-r6-standalone-baseline.md).

[Implementation and test evidence](docs/wp1444-exterior-traversal.md).
The checkpoints below are historical and do not override this baseline.

Current cumulative candidate: **WP1546 v3.66 live-profile r2**, tracked
separately in [config/current-candidate.json](config/current-candidate.json).
[WP1546 changes and evidence](docs/wp1546-live-controller-profile.md) records the
pre-game Input tab, single/dual Move and hand choices, camera-failure gamepad
fallback, same-pipeline reference handoff and its exact emulator Load/Exit review.
Physical optical gameplay and frame-rate acceptance remain pending.
[WP1545 input freshness](docs/wp1545-tracking-readiness.md) and
[WP1544 continuation](docs/wp1544-continuation.md)
record the restored local emulator and prior runtime checks.
The accepted physical baseline has not been promoted.

[WP1547 optimization content](docs/wp1547-optimization-content.md) adds pinned
MOP and Atlas assets as a separate content package. The owner's supplied
Purists 5.0.7 archive now passes source review. Expansion Delay was removed
from required scope, and the existing loading-screen implementation was
accepted by the owner. [Current requirements](config/product-requirements-v2.json)
and [content profile v6](config/content-profile-v6.json) record that amendment
and the reviewed Purists resource priority.
The WP1547 packaged data-path
configuration passed a native RPCS3 save-load/frame trial and is tracked in
[config/current-content-candidate.json](config/current-content-candidate.json).
[WP1548 Video style draft](docs/wp1548-presentation-settings.md) adds a saved
CRT/Scanlines control; native compilation and both saved-style startup trials
pass, while the new menu interaction remains unreviewed. This draft leaves
the WP1546 build with the external Move tester unchanged.

**Current hardware test: WP1552 v3.75**, recorded separately in
[config/current-hardware-test.json](config/current-hardware-test.json).
It combines Move r2, MOP/Atlas, CRT/Scanlines, the reliability resource fixes
and the corrected stereo implementation with faded CRT borders.
[Installation and test guide](docs/wp1552-combined-hardware-test.md).
All five stereo layouts and the exact combined frame-packed/CRT content load
pass native RPCS3 reviews. Zero depth aligns sampled world geometry; small
eye-color differences remain in sky/atmosphere. Physical HDMI, Move plus 3D,
menu interaction and target frame rates remain pending. The accepted baseline
and the external Move tester's WP1546 r2 build remain unchanged.
[WP1553 private Purists addon](docs/wp1553-purists-content.md) now adds the
owner-supplied 5.0.7 content over this combined engine. Its native existing-save
load and package checks pass; new-game, expansion/gameplay and physical acceptance
remain pending. [Content identity](config/current-purists-content-candidate.json).
TES3MP implementation continues.

This repository is the staged PS3 port of OpenMW 0.51.0. The required product
scope includes full Morrowind, Tribunal, and Bloodmoon support; DualShock 3;
single Move plus Navigation Controller; dual Move; native 720p60 and 1080p30
profiles; 720p frame-packed/frame-sequential and 1080p side-by-side stereoscopic
output; optional CRT/scanline filters; Lua; a console UI and XMB virtual keyboard
with retained keyboard/mouse support; a user-adjustable stereo depth scaler;
certified Vanilla+ content and Loading Screens Diversified; TES3MP;
Tamriel Rebuilt compatibility; SPU
acceleration; and an isolated, optional CECHA/CECHB research backend.

The bootstrap has advanced through the direct render-record renderer, pinned
Cell dependency runtimes, a completely linked OpenMW game shell, native
MyGUI/world/shadow bridges, transactional pre-game profiles, native pad/Move
input, tracked hands and combat, and continuous collision-resolved dual-Move
ArcDash. WP-525's v0.73 game-shell keeps that complete feature graph while
reducing loadable PPU text by 9.660 percent and the finalized package by 8.487
percent. WP-530's v0.74 diagnostic adds a first-statement `main` record and an
ordered trace through pre-game and renderer handoff without weakening the
production success gate. WP-535's v0.76 runtime prefix deterministically orders
the PSL1GHT heap and syscall initializers plus Newlib's meta-lock before GCC
13's first libstdc++ constructor. The exact v0.76 SELF records
`main_entered`, `game_shell_begin`, and `pregame_enter` under the static
decoders in both RPCS3 0.0.30 and 0.0.42. It then remains in the intentionally
interactive pre-game loop in the production build. WP-540's diagnostic-only
v0.77 automates the default DualShock 3 selection and proves exact pre-game
save, return, binding publication, and renderer handoff on both emulators. It
also corrects the old entry-marker gate: schema 4 shows that a second
`rsxInit` fails with `CELL_ENOMEM` after the pre-game display owns the process
RSX context. WP-545's v0.78 transfers that one process-lifetime context into
the game renderer. Both pinned RPCS3 static interpreters now record one RSX
allocation and complete schema-5 readiness for the device, sink, first frame,
native markers, pre-game binding, and a 1280x720 surface. A later cross-TOC
Newlib malloc-lock fault still prevents post-shell stability in that artifact.
WP-550 rebuilds the high-TOC SQLite, libpng, and FFmpeg archives with
`-mminimal-toc` and links the complete image with one 51,504-byte TOC. Its
v0.82 no-assets update adds the generated OpenMW configuration, defaults, and
349 free runtime resources. RPCS3 0.0.42 loads all three `/app_home` runtime
layers without an ABI or RSX fault, then exits peacefully at the explicit
user-owned-content boundary. Content-backed engine execution, live gameplay,
and physical-console proof remain open, so this is not a playable release.

WP-555 through WP-565 mount the external user-owned GOTY data without copying
it into Git or the engine package. Explicit little-endian classic-BSA decoding,
contextless capability fallbacks for the native RSX front end, and an LV2
recursive VFS index advance RPCS3 0.0.42 through all three archives, Lua 5.4.8,
the bundled fonts, and MyGUI core/skin loading. The bounded interpreter run
remains stable at 1280x720. UI DDS loads then report `code 1`; sustained content
execution, the first in-game frame, gameplay, and physical-console proof remain
open.

WP-570 through WP-585 make DDS headers, ESM3 values, and four-character record
codes explicitly little endian; suppress legacy OSG texture/program compilation
only where the native RSX bridges already own those resources; and answer OSG's
unsupported 3D/array texture-capability queries without advertising those
features. The diagnostic v0.96 owned-GOTY run reaches all bundled Lua scripts,
physics/navmesh startup, renderer configuration, and interface localization for
the full sustained RPCS3 window with zero fatal or legacy-GL lines. Production
v0.97 restores the interactive pre-game gate and remains there without an
automatic handoff. A first presented in-game frame, live gameplay, and
physical-console proof remain open.

WP-590 through WP-595 cross the first live render boundary. Common assets now
load on demand, the RSX command host reserve is 2 MiB, probe-only readback is
lazy, and transient native UI resources use bounded observer-backed caches.
OpenSceneGraph no longer calls a null framebuffer-status entry point while
reporting unsupported legacy GL state, and the PS3 audio stream has an
allocation-free low-memory fallback. Diagnostic v1.04 loads the owned GOTY
masters, starts title music, continues native UI rendering for a bounded
208-second RPCS3 static-interpreter run, and records zero fatal lines. This is
emulator evidence for a sustained title/menu render loop, not yet proof of
menu interaction, live gameplay, or physical-console operation.

WP-600 sustains that owned-GOTY title/menu workload with a 64 KiB-page Cell
heap and released texture staging. WP-605 then brings the PSL1GHT pad backend
up to SDL 2.31's current GameController ABI: seven-port `ioPadGetInfo2`
detection, stable late hotplug events, correct DualShock face-button semantics,
real-port state reads, and the required non-null open callbacks. Diagnostic
v1.14 completes OpenMW's late `SDL_GameControllerOpen` path and remains active
for controlled 176-second and extended 329-second RPCS3 runs with zero fatal
lines. A human-observed in-game button response, real DualShock 3, and physical
console operation remain open evidence boundaries.

WP-610 retains PSL1GHT's physical USB keyboard and mouse path and connects
SDL's screen-keyboard callbacks to the native PS3 XMB OSK. A keyboard on the
single initialized USB keyboard port suppresses the OSK; otherwise OpenMW's
ordinary `SDL_StartTextInput` lifecycle opens an on-demand, 4 MiB OSK session
and returns surrogate-safe UTF-8 through SDL text events. The GCC 13 archive
and full OpenMW link pass their static gates, and diagnostic v1.15 passes the
owned-GOTY schema-5 RPCS3 engine-running gate with zero fatal lines. RPCS3's
normal startup does not focus a text field, so positive OSK display, committed
text, cancellation, and physical-keyboard suppression remain explicit real-PS3
acceptance checks.

WP-615 adds persistent `OFF`, `SCANLINES`, and `CRT` presentation modes to the
native pre-game page. Disabled mode allocates no filter geometry and submits
no filter draw or copy; enabled modes use bounded final-surface overlays, with
two isolated eye scissors that exclude the 30-row gap in frame-packed 720p.
It also transfers the still-registered pre-game display buffers with the one
process-lifetime RSX context instead of freeing live scanout memory. A pinned
RPCS3 static-interpreter run reuses those buffers and sustains the owned GOTY
title/menu path for 112.871 seconds with CRT active and zero fatal lines.
Production v1.16 disables diagnostic navigation. WP-620 supplies the verified
owner-only GOTY content layer without replacing `EBOOT.BIN`. Kevin completed
the resulting physical-console test: the retrieved config exactly matches the
WP-620 selection layer, and the latest ordered trace reaches pre-game readiness
and renderer-handoff sequence 6 before returning to XMB. This removes the old
no-content ambiguity and confirms a remaining failure inside
`GameShell::begin` before OpenMW engine startup. WP-625 v1.17 is an engine-only
diagnostic with paired append-only checkpoints around each handoff operation;
the next hardware run needs only its new handoff trace. A host decoder validates
and classifies the latest launch in that trace without changing the finalized
package. OSK and filter visual acceptance resume after this boundary is stable.

WP-515 adds the deterministic, no-assets content-profile pipeline. WP-630
corrects the product boundary: Modern Gamepad UI is OpenMW 0.51 engine code and
free resources, enabled by default in the PS3 packed settings, not a fifth
user-supplied mod. Kevin's local GOTY source validates all Morrowind, Tribunal,
and Bloodmoon masters and archives. The v2 certified profile remains incomplete
until user-owned, version-locked sources and reviewed load order are supplied
for Patch for Purists, Morrowind Optimization Patch, Project Atlas, and
Expansion Delay. Content stages are generated outside Git and are never
redistribution artifacts.

WP-635 adds the persistent production-facing display contract without replacing
the pending WP-625 hardware package. The pre-game page now carries exact
720p/60, 1080p/30, and 720p frame-packed/30-pair profiles plus a frame-packed-
only 0.0x--2.0x stereo-depth control. A migration-safe version-2 16-byte record
retains version-1 input/filter settings. Native mode selection, live per-eye
draw routing, fixed-UI duplication, and performance proof remain the next
renderer integration boundary.

WP-640 connects that contract through the source renderer without replacing
WP-625. Frame-packed gameplay exposes a logical 1280x720 OpenMW surface, routes
OSG's exact left/right half-width traversals into two full-resolution RSX eye
targets, routes each stereo-culled fixed-UI packet once at zero disparity, and
composites one 1280x1470 pair with a blank 30-row interval. A full-viewport
single-pass UI producer can still target both eyes. The OpenMW overlay consumes
the saved depth step as eye-separation scale while forcing multiview, custom
views, and head tracking off. Host and Cell compilation are evidence only; the
pending WP-625 trace still gates the next package and physical HDMI/performance
acceptance.

WP-645 makes those display-profile frame-rate targets govern production flip
cadence. An epoch-based 60/30 Hz planner queues RSX flips 1 ms before their
vblank deadline, skips overdue slots instead of bursting, and exposes waits,
missed slots, clock resets, and failures. A focused GCC 13 Cell probe passes
four real 1920x1080/30 frames in RPCS3 with planned waits and no missed or
rejected slots. This caps presentation rate; physical sustained-performance
acceptance remains open behind the unchanged WP-625 handoff diagnostic.

WP-650 makes video-mode restoration use only a complete live buffer pair whose
recorded pitch and height can represent the restore target. WP-655 makes the
forward transition transactional: it plans all scanout capacities, allocates
or adopts the full pair, registers it, and only then performs a blocking mode
switch. Frame-packed startup preserves a safe ordinary-720p bridge, and
pre-game buffers remain owned until the requested mode is confirmed so a
partial failure can restore the incoming mode. The final RPCS3 0.0.42 probe
passes 720p-to-1080p, four 1080p/30 frames, and exact 720p restoration with no
missed slots. This is source/emulator evidence only. The supplied WP-530 trace
still stops at coarse renderer-handoff sequence 6; WP-625 v1.17 remains the
unchanged hardware package, and its 32-step handoff trace is still required.

The subsequent physical WP-625 run did not leave that dedicated trace file.
WP-660 v1.18 therefore supersedes it as the bounded hardware diagnostic: every
exact checkpoint is independently closed to both the WP-625 path and the
already-proven WP-530 startup path. Its XMB title is explicitly
`OpenMW PS3 WP660 Handoff Trace`, with version `01.18`, so the installed EBOOT
is visually attributable before Start Game. The package is still engine-only
and preserves the installed WP-620 owner-content layer. The next run must
return the WP-530 trace; the dedicated file is useful but optional.

WP-665 defines and instruments the joined maximum-load requirement: Dual Move
with two visible tracked hands plus 720p frame-packed output at 30 stereo pairs
per second. It records fresh input time, frame work, pair interval, and cadence
misses in one durable trace and sheds optional CRT/scanline filtering after
three consecutive misses while always preserving tracking, hands, stereo eyes,
and fixed UI.

WP-670 connects the remaining quality directives. Protected tiers omit RSX
caster submissions for out-of-budget shadow cascades and publish a neutral
replacement so the fixed three-cascade world-shader contract remains valid.
OpenMW's terrain chunk distance scales to 100/75/50 percent without changing
camera range, fog, objects, actors, stereo, input, or UI. OSG still extracts the
suppressed shadow bin, so this is a GPU-pass reduction rather than a claim that
all shadow CPU work is gone. A focused RPCS3 1080p/30 run passes the forced
protected-tier consumer check and ordinary production frame plumbing. The
physical ten-minute dual-Move/frame-packed acceptance remains pending until the
WP-660 WP530 fallback trace is decoded and renderer startup is stable.

WP-675 adds the first owned SPU workload: one lazy, persistent worker decodes
bounded raw LZ4 blocks used by OpenMW's navmesh-cache load path. Requests above
48 KiB compressed or 96 KiB decoded, plus every initialization, timeout,
protocol, or decode failure, fall back to OpenMW's unchanged PPU LZ4 call. A
focused RPCS3 Cell probe passes 64 persistent jobs and verifies 2 MiB of output,
one malformed block, one bounded rejection, and clean worker shutdown. The full
OpenMW Cell image links with shutdown telemetry. Physical coexistence with
GEM's five requested SPUs and any console performance benefit remain unclaimed;
WP-660 is still the hardware checkpoint.

WP-680 through WP-755 pin TES3MP 0.8.1 and CrabNet, bring their Cell transport
into the pre-game/game-shell handoff, publish local identity/loaded/position/cell
state plus health/magicka/fatigue, retain remote GUID-keyed players, bridge
complete snapshots into bounded OpenMW actor slots, and match the stock
server's exact pre-init and post-load request contract. A dedicated two-client
run now places a native anchor and a Cell/RPCS3 peer in the same stock-server
cell: both directions receive exact identity, dynamic stats, position, and cell
state, and the anchor observes the Cell peer's disconnect. The stock server's
separate loaded-cell membership packet is now published so same-cell vitality
deltas are forwarded. This is focused Cell transport evidence, not
cumulative-game entry or physical remote-actor rendering. WP-755 v1.20 was the
hardware-test package at that checkpoint; its physical run remained pending.

WP-760 moves pthread initialization ahead of C++ global construction and gets
the cumulative TES3MP/RSX/OpenMW image through application entry. WP-770
through WP-805 then establish a legal minimal-content engine loop, survive the
first live world boundary, submit real NIF geometry through the native RSX
backend, present it, and independently read back a non-empty 1280x720 frame.
The final WP-805 gate repeats that path with Kevin's owner-linked Morrowind,
Tribunal, and Bloodmoon files and never places those files in a distributable
package.

WP-810 through WP-887 make that full-GOTY path fit the PS3 memory envelope.
Streaming global-reference lookup, compact ESM indices, bounded validation,
early readback release, bounded audio, camera-path reuse, cache eviction, and
a PS3-only compact quaternion-key representation leave enough memory to rebuild
the player from first to third person. Lean v1.66 passes the owned-world,
framebuffer, audio, and ordered camera-transition gates with no `bad_alloc` and
with deep allocation telemetry compiled out unless explicitly requested.

WP-888 crosses the first deterministic gameplay-action boundary. Its owner-only
Lua diagnostic writes only normal `self.controls` fields, moves the player
35.804 world units through OpenMW actor/physics simulation, records no position
reset, and then observes another successfully presented native-world frame with
38 world draws. The v1.67 runtime trace is sentinel-gated and the ordinary path
does no file or logging work per frame. This is RPCS3 proof of bounded movement
and continued rendering, not yet a physical DualShock 3 input or console
performance certification.

WP-889 moves that proof into OpenMW's SDL controller-action consumer. The first
v1.68 run moved through the left-stick binding but exposed an unsupported
premultiplied-alpha state when Circle opened Inventory. v1.69 adds the missing
native MyGUI/RSX blend mode, moves 35.999 world units through
`A_MoveForwardBackward`, opens `GM_Inventory` through SDL B and `A_Inventory`,
and then presents frame 360 with 38 world draws. This certifies the downstream
SDL/OpenMW action and Inventory renderer path in automated RPCS3 evidence only.
Kevin has not yet seen in-game geometry on the physical PS3; its Game Start/XMB
boundary and physical DualShock 3 event generation remain unproven.

WP-890 v1.70 refreshed the repository-generated legal-triangle cell onto the
current engine and passed the static-interpreter RPCS3 gate, but a post-package
trace audit found its hardware instructions were wrong: the diagnostic EBOOT
automatically selected CRT instead of waiting for the documented manual,
filter-off launch. WP-890 is retired as a hardware candidate.

WP-891 v1.71 is the corrected current first-visible-world hardware target. Its
self-identifying automation selects DualShock 3, TES3MP, and 720p60 while
retaining presentation-filter OFF, then starts without requiring controller
input. The generated stage and exact final-package stage both activate the
interior, submit one world draw and 116 geometry uploads, complete presentation,
and record zero fatal lines. It requires no base package and contains no
Bethesda or third-party content. This remains automated RPCS3 evidence; visible
geometry stays `not_tested` until Kevin observes the physical display.

WP-892 audits all 25 product requirements and explicitly records that the port
is incomplete: no physical run has shown in-game geometry, the four external
Vanilla+ sources are absent, and frame-sequential, side-by-side, and optional
CECHA/CECHB execution were not implemented at that checkpoint. WP-893 closes
the two ordinary stereo implementation gaps. Saved frame-packed,
frame-sequential, and side-by-side profiles now share native eye routing but
use distinct RSX composition and cadence. Isolated RPCS3 runs pass mono,
side-by-side, and frame-sequential contracts; frame-packed HDMI and all
physical visual/performance claims remain pending. This does not claim that
single-player or TES3MP works on hardware, and WP-891 remains unchanged.

WP-894 makes single-player and TES3MP start-to-visible-world separate emulator
gates over one shared engine image. A startup-only diagnostic sentinel selects
single-player; its absence preserves the WP-891 TES3MP automation. Otherwise
the EBOOT and generated-world payload are identical. Static-interpreter RPCS3
runs pass cell activation, one world draw, 116 geometry uploads, and the closed
presentation trace in both modes; single-player has no TES3MP config or packet
activity, while TES3MP completes the stock-server startup response. This is not
normal-play or physical evidence. Kevin has still never seen in-game geometry
on hardware, no WP-894 package exists, and WP-891 v1.71 remains the frozen
physical target.

WP-1166 v1.97 was the physical rolling baseline after WP-891; WP1444 v2.71 r6
now supersedes it. At that earlier checkpoint, Kevin observed the normal OpenMW main menu with title
audio on a physical PS3. New Game reached the `Imperial Prison Ship` interior
load, and Load reached a frame/input loop with 638 frames and 639 input samples
before a MyGUI native packet status-9 (`BackendRejected`) exception. The
captured loading image is magenta; correctly rendered in-game geometry and
stable gameplay are still not confirmed. The byte-identical milestone
installer is retained under
`artifacts/milestones/wp1166-v1.97-physical-menu-gameplay-baseline`. This is a
physical boot/menu/content milestone, not a playable-release or TES3MP claim.

WP-1168 hardens the next single-player boundary without replacing that
milestone. Fixed MyGUI resources now retain 64 geometry and 129 texture slots
in the shared RSX backend; world residents rotate deterministically under slot
pressure. An exact-EBOOT static-interpreter RPCS3 stress run reaches the cabin,
submits 15 world draws, moves 40.636 units, and opens inventory with no UI
rejection or fatal line. This is emulator evidence only. The physical status-9
repair, magenta output, correctly rendered visible world, and stable gameplay
all remain open; no WP-1168 hardware package exists.

## Source boundaries

- `upstream/openmw` is pinned to OpenMW 0.51.0 and remains unmodified during
  bootstrap.
- `reference/openmw-vr` is a read-only interaction reference and is excluded
  from default builds.
- Kevin's Quake II PS3 checkout remains external and read-only. It is audited
  under WP-015 before any donor code is considered.
- Bethesda game data, videos, and third-party mod archives are never tracked.

The local legal GOTY installation is runtime input, not source. Engine update
packages will follow the rolling-baseline model proven by the Quake II port:
only executable/metadata deltas are emitted until the base content layout
actually changes.

## Bootstrap status labels

Every capability is reported as one of:

- `compile_only`
- `emulator_tested`
- `real_hardware_tested`
- `not_tested`

A compile or RPCS3 result is never represented as physical-console evidence.

## First commands

The build scripts run in the pinned Ubuntu/WSL environment. WP-100 also requires
a separately installed `libCg.so` matching `config/shader-toolchain-lock.json`;
the library is never bundled.

```sh
./scripts/build-probe.sh
./scripts/package-probe.sh
./scripts/build-rsx-probe.sh
./scripts/package-rsx-probe.sh
```

See `docs/adr/` for the current decisions and `config/` for immutable source
and toolchain identities.

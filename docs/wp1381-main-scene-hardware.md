# WP1381 ordinary New Game and hardware payload

The full port goal remains active. This work stages WP1379's main-camera clear
correction over the delivered WP1375 menu-first payload, validates that exact
hardware payload through ordinary New Game, and prepares version 02.46.
ROOT still contains the older WP1350 baseline; never build it directly.

`tools/prepare_main_scene_hardware_wp1381.py` verifies the WP1379 native audit,
isolation and identity before copying the unchanged isolated EBOOT. The 398-file,
63-directory payload preserves configuration/settings exactly. Only EBOOT,
PARAM.SFO and the passive package label differ from WP1375. Game assets, saves,
private diagnostic keys and automatic world/chargen entry are excluded.

- Stage: `artifacts/diagnostics/wp1381-main-scene-hardware-v1`.
- EBOOT: `e303a73788b536ed98d2a15cf0f40403dfefcbac2ea6d5931edc407485f47623`.
- Manifest: `d787838752cff48830edc01e6ea1f495be35ed2411ed2ba18793ddb3268208ed`.
- Guest pre-game profile: `OPENMWPS3-W1379`; private key suffix `.w1379of`.
- 42 selected game objects: three rebuilt by WP1379, 39 retained.

`wp1381-new-game-rpcs3-0001` is CLOSED after 613.020 seconds. All 50 scoped
checks pass; 398 payload/six owner file audits and all restoration pass. Generic
session gate remains false. Zero fatal/ENOMEM lines, no New Game exception and no
main-clear installation failure. Seven host-authored commands select New Game,
enter one OSK character, accept, confirm the name, dismiss the tutorial, request
a native frame, and finish. Each action follows an observed screen; no timed
input schedule, guest-log polling, movement or internal chargen automation.

The 40 durable New Game checkpoints match stdout exactly. Dispatch takes
250.152363 seconds in the static interpreter; this is not physical performance.
The native 1280x720 capture passes size, FNV and lossless PNG verification. Manual
inspection shows the ship, Jiub, guard and crosshair. Eleven owned-window captures
document the menu, delayed transition, OSK, name and tutorial. Host 0003/4/5 are
byte-identical to the inspected main menu. The tutorial still refers to mouse
look; controller wording needs further work. The fixture lacks new_game.webm,
so movie playback remains untested. Full chargen/gameplay and FPS remain open.

Frozen tools/inputs and evidence:

- `reports/input/wp1381-new-game-inputs-v1.json` freezes 22 inputs before launch.
- `reports/input/wp1381-new-game-tool-derivation.json` records counted changes
  from the prior runner/assessor; the interactive helper is unchanged WP1373.
- `reports/input/wp1381-new-game-review-v1.json` audits the closed run.
- `reports/input/wp1381-new-game-visual-v1.json` seals inspected images.
- `reports/input/wp1381-package-tool-derivation.json` reproduces both package
  tools and pins the four previous display-mode reviews to this same executable.

The previous frame-packed/mono/sequential/SBS fixtures are distinct from this
menu-first package. Each passes 40 checks with the same EBOOT; they establish
scoped emulator rendering, not physical stereo timing or complete maps/chargen.
The hardware install/test instructions are in `docs/wp1381-hardware-check.md`.

Signing and independent package audit pass: 398 files, 63 directories, 461
items, title OMWP00010, APP_VER/VERSION 02.46. The final install-over GNPDRM PKG
is 26,618,240 bytes with SHA-256
`d80275608256e9cd9ba51f78eaad06bf0e1d6b28fc0f67d8b2b90a543bfe5b44`.
`reports/input/wp1381-hardware-package.json` rehashes both payload stages, exact
runtime evidence and all four prior profile reviews. Package log:
`reports/input/wp1381-hardware-package-v1.log`. No physical freeze fix or
production-baseline promotion is asserted.

All handles are terminal: staging 56539 (runner 37576), runtime 43513 (runner
18484/RPCS3 37208), signing 99405 (runner 16028). The controller helper exited;
shared leases are released and MAG was notified. No native compilation occurred.

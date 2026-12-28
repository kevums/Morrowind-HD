# WP1366: controller prompts, maps and ordinary New Game

The candidate preserves the menu and map rendering work from WP1361-1365.
It fixes the four movement-action labels in the New Game tutorial and the
unsupported `%zu` map-queue diagnostic. The hardware image has now passed
ordinary name entry, tutorial confirmation and a short forward movement test.
Full character creation, ship exit and actor-preview rendering remain open.

## Implementation and native evidence

Controller defaults bind the combined forward/back and left/right channels,
while the tutorial requests their discrete action names. A PS3-only fallback
follows the configured combined axis, axis-binding inversion, channel inversion
and weight sign. Existing explicit direction bindings take precedence. Unbound
actions stay unbound; gameplay bindings and desktop behavior are unchanged.
The vanilla mouse-look wording has not been changed.

Source-v1 is prepared over WP1365 identity
`e3c38feed39433ff50509c73d72b47d34539370bc4b2bb33df91dfe5e41a2109`.
Host-v1 failed to link an unused SDL keyboard-name logging boundary. Host-v3
passes all 18 PS3 cases using exact engine lookup bodies, real OICS/TinyXML,
actual axis events, ASan/UBSan and full compiler-generated dependencies. The
original PS3 lookup reproduces eleven missing-label cases; desktop results
remain unchanged. No SDL device backend is simulated or certified by this test.

Nativepack-v1 retains 36 selected units and rebuilds bindingsmanager/globalmap,
for 38 total. Both controls reproduce; original inputs restore. The independent
3,982-file audit passes with 585 imports and zero savres branches. Native identity:
`51818b36177ff374aa0a249534b7e8c7dea226d04e93a3061185e2f8fa51f5a1`.
Raw ELF: `402c5f9762f6f7b9bddacf4fabbd8933855114e13fabefffdf7af852af272037`.
Production-source baseline remains WP1350; do not build unmodified ROOT and
assume it contains this isolated candidate.

Hardware isolation preserves all five executable sections and applies 152
fixed-length string changes. It uses OPENMWPS3-W1366 and starts at the main menu.
The stage contains 398 payloads with no owner game data or saves. Isolated EBOOT:
`289b62917a5b1409c5e105dd7764364aceaa623dd923dc83a09a3630795029df`.
After the first CLOSED run, a stale descriptor count of 34 was corrected to the
audited 38. All payloads were rehashed unchanged; original CLOSED metadata remains
intact. See `wp1366-stage-metadata-correction-v1.json`.

## CLOSED ordinary New Game checks

Each run uses this exact hardware image and external controller input, with
only native renderer capture enabled. All 44 structural checks pass in each;
398 payloads plus six owner files audit, temporary input/configuration restore,
RPCS3 stops and the shared lease releases. The inherited generic session gate
remains false. Every accepted image was pixel-hash verified and converted
losslessly before visual review.

- Prompt-v1, 494.511 seconds: name entry reaches the textured ship with two NPCs;
  all four left-stick directions replace the previous None labels.
- Movement-v1, 498.306 seconds: the tutorial remains open. NPC pose/lighting
  changes do not establish player movement. Semantic movement acceptance is
  false even though the structural checks pass. The package gate rejects it.
- Movement-v2, 564.365 seconds: a later one-second Cross press activates the
  tutorial button; the guard starts escorting. Forward input moves the player
  toward the crate/wall, with the gameplay crosshair visible and tutorial absent.

Read-only inspection of the owner CharGenWalkNPC script and CLOSED timestamps
explains the first movement failure: the tutorial appears after guard travel
and speech; the initial 437-second press was early. The repeat uses Cross at
490 seconds, forward at 505-515, capture at 535 and a 550-second observation.
No game input-routing change was needed. Scripts and failed evidence remain
available; package acceptance selects prompt-v1 and movement-v2 explicitly.

## Remaining work

Complete the ordinary ship/deck/race/class/birthsign/review route and save/reload.
Map evidence covers initial mono publication and short in-cell exploration;
cell crossing, pan/zoom, exploration persistence, stereo and hardware FPS remain
unverified. The native queue-counter format fix has not been observed in a new
map run yet; WP1365's unreadable pending counter remains a failed historical gate.

A source review found a preview consumer blocker: OsgMyGuiBridge substitutes
DummyBlack when a Texture2D has no CPU image, while CharacterPreviewRTTNode
creates an offscreen render target. That is consistent with the earlier blank
preview, but does not prove every preview draw already works. Prefer a GPU
texture consumer with explicit target lifetime/state ownership rather than a
full CPU readback on each preview frame.

## Hardware delivery

WP1366 v2.41 package generation and the independent final audit pass. All 398
source/package payloads match the exact tested hardware image; no owner content
or save fixtures are included. The final package is 26,596,112 bytes, SHA-256
`ea6e03c5226ce921f98714f48efbe7246e16be70fa0a6ed39983525f606066d6`.
See `docs/wp1366-hardware-check.md` and `reports/input/wp1366-hardware-package.json`.
All runtime sessions are CLOSED; no native build or shared runtime reservation
remains. The production-source baseline and overall goal are not promoted or
marked complete by this development hardware delivery.

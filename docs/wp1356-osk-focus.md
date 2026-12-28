# WP1356: asynchronous OSK focus requests

The CLOSED WP1354 ordinary New Game run loads the PS3 name keyboard, then
calls the guest OSK abort API less than one millisecond after its open marker.
The text dialog focuses its edit box during construction; modal registration
changes focus before onOpen restores the edit box. SDL previously opened the
asynchronous keyboard immediately, aborted it on a temporary loss of focus,
and ignored another open while the old keyboard was still active.

The candidate reconciles the last begin/end request at the SDL event pump,
after physical-keyboard polling. An open requested during an actual async
close waits for UNLOADED. Ordinary successful completion and user cancellation
do not reopen the keyboard. A real focus loss suppresses pending text delivery.
Quit processes its close request synchronously. Load, abort and allocation
failures require a new caller request rather than retrying every frame.
The existing 2 MiB reservation/release and disabled diagnostic-name path remain.

The host harness compiles every actual driver function unchanged, replacing
only includes with explicitly mocked SDL/PSL1GHT types and calls. This tests
the driver lifecycle, not the PS3 ABI or OSK UI. Thirteen cases run under ASan
and UBSan. The shipped control fails seven expected lifecycle cases; the
candidate passes all thirteen. The first host attempt only failed a fixture
include-count assertion (eleven includes, not ten); corrected attempt v2 passes.
Evidence: `artifacts/diagnostics/wp1356-osk-focus-host-v2/result.json`.

Native work starts from WP1350, not the unaccepted WP1355 map candidate.
The builder reproduces the shipped SDL events object exactly before replacing
only that archive member, retaining the other 147 members including WP1312
controller reconnect. It reconstructs the three unchanged game archives and
requires byte-identical WP1350 archive hashes. All 34 controlled game objects
are retained. No authoritative source or build archive is overwritten.

Runtime preparation reuses the 152 reviewed WP1353 data-string replacements,
checking new offsets against all five executable sections. The test stage
changes only EBOOT in the 398-file WP1353 payload and reuses its isolated test
profile. This is a candidate; ordinary character creation and hardware
compatibility remain unaccepted until runtime evidence is reviewed.

The native build and finalization are complete. Raw ELF SHA-256:
`992b7be2a3a00a8f6df8347ce85a5d385313e588517808e6331c4616fdd1ce52`.
Menu-isolated test EBOOT:
`2aff3e61f260de6175f405290e516a40b40fbea37e16758eb3ef5ad3c0d51e1d`.
The independent audit verifies 3,432 files, 45 protected originals, all 398
test payloads and 585 imports. Only EBOOT differs from the WP1353 test stage.
The executed host boundary report is copied to
`reports/input/wp1356-osk-focus-host.json`; native audit is
`reports/input/wp1356-native-audit.json`.

## CLOSED ordinary-entry observation

`reports/runtime/wp1356-osk-focus-rpcs3-0001` is CLOSED after 495.417 seconds.
The unchanged WP1354 external-input harness presses Cross once on New Game.
All 35 scoped entry checks and the 398+6 post-run payload audit pass; inherited
generic session gate remains false. Configuration/input restore and the shared
lease is released; MAG receives the CLOSED notice.

The keyboard opens at RPCS3 time 363.424215 seconds and reports LOADED.
There are no guest abort calls or UNLOADED events through the rest of the
observation (approximately 132 seconds by the runner clock, including cleanup).
There are no fatal/ENOMEM lines. This reproduces the ordinary entry and avoids
the prior immediate abort, but enters no name and does not establish scene
visibility or full character creation. Review:
`reports/input/wp1356-osk-runtime-review.json`.

The next observation uses the same executable and an external controller to
select one keyboard key, press Start to accept it, and confirm the name dialog.
It must establish a normal SDL text event and engine name-committed event;
diagnostic automatic-name and chargen features remain disabled.

That follow-up is now CLOSED:
`reports/runtime/wp1356-osk-name-entry-rpcs3-0001`, 494.209 seconds. It uses
the same EBOOT, plus external Cross at 420 s, Start at 423 s and Cross at 430 s.
The keyboard unloads successfully with result 0, emits a one-byte SDL text
event, frees its 2 MiB container, and the engine commits a one-byte player name
and advances creation_stage to 1. There are no guest abort calls, diagnostic
auto-name events, fatal errors or ENOMEM. All 35 entry checks and the 398+6
audit pass; restoration and lease release complete, and MAG is notified.
`reports/input/wp1356-name-entry-review-v2.json` additionally requires the
creation-stage advance and container release beyond the initial review.

Ordinary controller name entry is accepted in RPCS3. Full chargen, prison-ship
scene visibility, subsequent physical-keyboard interaction and PS3 hardware
validation remain open. This is not a new delivered hardware package or a
production-baseline promotion.

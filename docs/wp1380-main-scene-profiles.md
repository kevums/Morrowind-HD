# WP1380 display-profile validation

WP1380 tests the unchanged WP1379 main-camera clear candidate in additional
display profiles. The full goal is ACTIVE. Latest hardware update remains
WP1375 v2.45; physical New Game and stereo freezes remain unresolved.

All observations use isolated EBOOT SHA256
`e303a73788b536ed98d2a15cf0f40403dfefcbac2ea6d5931edc407485f47623`,
the same 411-file saved-game fixture, gamepad, single player and depth step 10.
There is no new native build or production source change. ROOT remains WP1350;
do not build it directly. See [WP1379](wp1379-main-scene-clear.md) for source,
native audit, frame-packed evidence and the limits of this candidate.

## Protocol and tools

Each run uses the shared RPCS3 lease and static PPU interpreter. Interaction is
limited to the exact owned window and bounded virtual-pad commands. Guest logs,
memory and native framebuffer files are not inspected until RPCS3 is stopped.
Six commands open inventory, request its native capture, select global map,
toggle local map, close the menu and finish. No movement or New Game is requested.

`prepare_main_scene_profiles_wp1380.py` derives a runner, saved-selection helper
and closed-run assessor from frozen WP1379 tools. It retains the WP1379 guest
namespace and executable. All five display selections are checked for CRC,
unchanged source and preservation of controller/depth/filter/performance fields.
Python and PowerShell syntax checks pass. The v1 manifest freezes 26 inputs.

The v2 runner adjusts only expected runtime settings writes for 1080p modes:
the existing WP1332 engine code saves logical window width/height. It requires
1920x1080 for profiles 1/4 and 1280x720 otherwise, preserving every other byte
of the settings-write contract. It is a separate file so v1 evidence stays
reproducible. The v2 manifest freezes 31 inputs. Neither revision changes guest
code. The assessor separately reports stereo-target and native-image dimensions;
single sequential stills never establish left/right alternation.

## Mono 720p

`wp1379-main-scene-mono-rpcs3-0001` is CLOSED after 467.054 seconds. All 40 scoped
checks pass; 411 fixture/six owner files, configurations and temporary-state
restoration verify. The inherited generic session gate is false. No fatal,
ENOMEM or UI submission errors appear. The first-frame GPU trace reaches
`flip_complete`, with command/backend labels both 1340.

Five native 1280x720 frames and six owned-window captures were inspected. Early
native buildings are still appearing; later frames show loaded buildings,
terrain, NPCs, sky and HUD. The inventory frame shows character, clothing and
dagger. No blue horizon strip is visible, and all five native frames contain
zero exact initial-clear RGB (32,64,255) pixels. Global/local map selection and
return to world have host-window evidence only. Local map shows a small revealed
central area; correctness remains unaccepted. All 256 timing samples precede
inventory, so there is no menu performance comparison or hardware FPS result.

- [Closed mono review](../reports/input/wp1379-main-scene-mono-review-v1.json)
- [Mono visual record](../reports/input/wp1380-mono-visual-v1.json)
- [Saved-selection check](../reports/input/wp1380-profile-selection-check-v1.json)
- [v1 frozen inputs](../reports/input/wp1380-main-scene-profile-inputs-v1.json)
- [v2 frozen inputs](../reports/input/wp1380-main-scene-profile-inputs-v2.json)

## Sequential 720p

`wp1380-main-scene-sequential-rpcs3-0001` is CLOSED after 443.805 seconds.
All 40 scoped checks pass, with the same preservation/restoration guarantees and
no fatal/ENOMEM/UI submission errors. Profile 3/mode 2 is selected normally;
the renderer reports two 1280x720 eye targets and a 1280x720 presentation surface.
The first-frame GPU trace reaches `flip_complete`, with command/backend labels
both 2876. This passes the first-flip point in RPCS3; it does not resolve the
physical freeze seen in the user's older logs.

Five native frames and seven owned-window images are inspected. Later native
world frames show buildings, NPCs, terrain, sky and HUD without the blue strip;
all five native images contain zero exact initial-clear RGB pixels. The native
inventory shows the character, clothing and dagger, with dark breaks at the
waist/knees retained for separate appearance review. Character appearance
correctness is not accepted from this visibility check. Global/local maps and
return to world have host evidence only. The single presentation captures do
not establish alternating eye order or timing.

After exclusions, timing samples include 221 before inventory and 20 during
inventory, with none after closing. There is no controlled optimization
comparison or hardware FPS result. Generic session gate remains false.

- [Sequential closed review](../reports/input/wp1380-sequential-review-v1.json)
- [Sequential visual record](../reports/input/wp1380-sequential-visual-v1.json)

Mono runner 21876/session 55367 and sequential runner 21088/session 97758 are
terminal. RPCS3 PIDs 21176/29268 and their helpers exited; both leases released
and MAG was notified. Read-only WSL session 91278 also exited.

## Side-by-side 1080p

`wp1380-main-scene-sbs-rpcs3-0001` is CLOSED after 457.357 seconds. All 40 scoped
checks pass. Profile 4/mode 3 reports a 1920x1080 surface/logical window and two
960x1080 eye targets. Native frame dimensions match; the expected 1920x1080
settings write is the only allowed payload mutation. All 411 fixture/six owner
files and restoration checks pass. No fatal/ENOMEM/UI submission errors appear.
The first-frame GPU trace completes with command/backend labels both 3132.

Five native 1920x1080 captures and seven owned-window images are inspected.
Loaded world and inventory character/clothing/dagger are visible in both panes.
All five native frames have zero exact initial-clear RGB pixels and no visible
blue horizon strip. Global/local maps and post-menu world recovery have host
evidence only. The local map remains mostly black with a small revealed area.
Stereo preview dark breaks and 1080p UI readability remain unaccepted. All 256
timing samples precede inventory. Generic session gate remains false.

- [SBS closed review](../reports/input/wp1380-sbs-review-v1.json)
- [SBS visual record](../reports/input/wp1380-sbs-visual-v1.json)
- [Three-profile summary](../reports/input/wp1380-profile-summary-v1.json)

SBS runner 20240/session 82961 is terminal; RPCS3 PID 33328 and helper exited.
The shared lease released and MAG was notified. There are no active OpenMW
native builds or emulator observations. All 15 new native frames are readback
FNV/SHA256 verified and losslessly converted; all 20 host images have owned-window
identity and image hashes. Each run records 12 map and four preview publications.

## Next work

This is a validation checkpoint, classified PROGRESS. The previous goal turn
committed the renderer correction and frame-packed check as `a0aa9ff7`; this
turn adds mono, sequential and SBS observations without changing native code.
It does not complete the goal or promote a hardware update. WP1375 v2.45 remains
the latest package. The original PS3 first-flip stall, New Game failure, full
character creation, local-map correctness, performance and all original feature
requirements remain open. The sequential emulator result cannot identify the
cause of the physical failure in an older executable.

Prepare a concrete hardware update candidate from the audited clear correction,
retaining the New Game/GPU diagnostics and safe menu boot configuration. Validate
the exact package payload through the ordinary menu/New Game path before delivery.
Do not package the saved-game observation fixture or its private capture keys.
Do not claim the physical freeze fixed before physical evidence. The pending
request for the installed engine log remains unanswered; do not repeat it.

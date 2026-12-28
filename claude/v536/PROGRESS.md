# Progress on the 5.36 work order

The plan is `claude/v536/PLAN.md`. This file is the running record. Newest entry at the bottom.

Each entry: date and local time, the plan step, what was done, the evidence path, the result in numbers, and the
evidence class (physical PS3, RPCS3 or host fixture). Say plainly when something failed or was skipped.

Keep a short "State now" block at the top current, so a resumed session knows where to start.

## State now

(as of 2026-12-23 15:06 CST)

- **PAUSED by the owner (15:04: "pause now / stop all processes here"). Start nothing, not even a test, without a new word from the owner.** An automatic resume message is not such a word.
- 5.40 is delivered and unchanged: `outputs/OpenMW-5.40/`, package sha256 `c686da51…`, link `script540q`. The owner tests on the console; no console result known. Next package must be > 05.40.
- Results of the final tests, what did not run, how to go on and the list of follow-ups: entry "PAUSED on the owner's word" at the end of this file. The five tests not run: `claude/v536/run/queue539-not-run.txt`; the one-hour run: `claude/v536/run/soak540.sh soak540 20 1.1`.
- If the owner reports a problem from the console, answer that first. If they say a session is ready: `claude/pull/wait_and_pull.py` and look for `CELL_RESIDENT`, `CELL_PARK_SCRIPT`, "Execution of script", `BOATS_RESET`, `STRAY_`, `wand_menu_button`.

## Entries

### 2026-12-21 22:40 CST: mapping session

- Read both handovers, the Codex release notes 5.27-5.35, the Codex lab ledger, the shipped mod scripts and the
  engine ray path. No builds, links, emulator runs or console access. Nothing in the workspace changed except this
  folder (`claude/v536/`).
- Staged a read-only copy of the 5.35 mod payload with `tide535.flow.stage()` (341 files, hashes asserted by the
  function). It is in a temporary folder and will not last; stage your own.
- Found the boat's cost in Codex's own 5.35 emulator ride log: about 0.1 ms per ray with the native plan, 274 rays
  per sub-step, 3.29 FPS (plan section 5.1).
- Four background readers produced the reports now in `claude/v536/evidence/reports/` (Codex experiment ledger,
  5.35 link audit, inventory memory analysis, console log analysis). Their helper scripts are in
  `claude/v536/tools/`. Slot digests of both links: `claude/v536/evidence/link-audit-slots.json`.
- Results that shaped the plan (all read from existing records; nothing was measured anew):
  - 5.35's link already contains everything in Claude's 5.27 (85 of 104 slots identical, 16 Claude + Codex patch,
    3 Codex only). Build on it.
  - Physical PS3, 5.34: piloting adds about 50 ms a frame, almost all of it the main thread waiting for the Lua
    worker; about 0.044 ms per ray; median 1,649 rays in a slow frame.
  - Physical PS3, 5.34: each of the first three boardings took 4.1-4.6 MiB of free kernel memory for good
    (18.59 -> 4.27 MiB in 19 s); the arena gave back 1.5 MiB of a 24 MiB drop in used memory.
  - Physical PS3: the inventory window adds 6-9 MiB at an open and 4-8 ms of Lua sync while open.
  - Code reading: each script sandbox loads its own copy of every Lua module it requires (189 loads of 99 files
    for the inventory mod and UI Toolkit).
- Automatic resume set up: registry `claude/v536/RESUME.json`, an in-chat timer per chat, and the app's hourly
  scheduled task `resume-openmw-ps3-chats`.
- Work order finished and handed to the Opus 5.6 max-effort session at 2026-12-21 22:58 CST.

### 2026-12-21 23:03 CST: opus-work, step 1 done: 5.35 payload staged and its link reproduced

- Read the plan, both handovers, the four evidence reports and the memory notes the plan names.
- Staged the exact 5.35 mod payload: `claude/v536/work/stage535/` (341 files; Watercraft 173 files, 24,093,825 bytes,
  `b2cde31a...`; Inventory 166 files, 1,269,573 bytes, `fc3be29e...`; hashes asserted by `tide535.flow.stage`).
- Relinked tide535a from its own inputs with nothing compiled (`claude/v536/repro/repro.py`, log
  `claude/v536/logs/repro535a.log`, output `DIAG/psreal-balmora-delivery-v513-split520-repro535a`). `game.elf`
  (`93c66425...`), the finished image that gets signed (`1d1ccea1...`) and `eh-tables.bin` (`369edbf3...`) are
  byte-identical to the shipped 5.35. **Corrected 2026-12-21 23:45:** this line first said the signed `EBOOT.BIN` was
  identical too. It is not (`a55d4570...` against `dab5440b...`): the signing tool uses random keys, and signing one
  image twice gives two different files. Evidence class: host build. Compare links by the ELF and the finished image,
  never by the EBOOT hash.
- The relink took about 2 minutes.

### 2026-12-21 23:43 CST: opus-work, steps 2 and 3: hull scope written and proven on the host, measuring tools started

Evidence class of everything in this entry: host fixture or host build. Nothing here has run in the emulator or on the console.

- **Plan stage 0 (splitting one ray into lock, tree walk and narrow phase) is skipped on purpose.** The plan says the
  split only decides how much stage 1 buys. Stage 1 now counts its own time, segments and real rays
  (`core.ps3HullStats`), which answers the same question on the same link.
- **Hull scope** (`claude/v536/boat/HullScope.hpp`, engine side `engine.inc`, unit builder `build183.py`): one broad
  query per move collects the triangles near the hull. A perimeter segment that certainly touches none of them is a
  miss without asking Bullet. Every other segment still goes to the original `castRay`, so hits, objects, normals and
  ties are Bullet's own. Kill switch `hull-scope-off`; check mode `hull-verify` also casts the excluded segments.
- Host proof against real Bullet 3.17 (`claude/v536/logs/hull-host-tests.log`): 96 million segments (48 M segment test,
  36 M sweep, 12 M crowded path) with 0 wrong misses, then 24 million more with wrong hints added, also 0. All five
  deliberately broken versions are caught.
- **Terrain finding:** Bullet's ray walk and its triangle listing split the squares of a height field along different
  diagonals. The scope follows the ray walk's rule. Using the listing would have given wrong misses.
- Solver side (`claude/v536/mods/edit_collision.py` -> Watercraft `collision.lua`): the sweep, the recovery path, the
  sound probe and the perimeter check use the new calls. Without them the 5.35 path runs unchanged.
- Host comparison of the edited solver with 5.35's (`claude/v536/boat/lua/test.py`): identical answers in every mode.
  Longest run: 5 random worlds per mode, about 20 million rays, with slides, recoveries and sound probes. All ten
  deliberately broken versions are caught; one (motion exactly along an axis) was missed at first, so such moves were
  added to the random cases.
- Codex's own `lab/helm535/test.py` still passes unchanged (63 cases x 4 modes). `slides534`, `keel` and `voyager` are
  not run yet.
- Unit built: `DIAG/claude-hull-v536-b` (member 183, `ede4cfec...`; it adds a guard that drops the scope when the
  simulation time changes). `claude-hull-v536-a` is out of date.
- Measuring allocator built: `claude/v536/alloc/prof-a` (`baf44318...`): 5.35's allocator with owner sampling and
  `core.ps3Mark(text)`. Never for a package.
- Next: a link driver that adds my units to the 5.35 link, then the boat probe (board and leave five times, ride, shore).

### 2026-12-21 23:52 CST: opus-work, opus-work, step 2: both boat test links made, first ride started

- Unit `openmw-ps3/artifacts/diagnostics/claude-hull-v536-c` = the same object as `-b` (`ede4cfecd0d7...`), now with the
  parent receipt a link needs. `-a` and `-b` are out of date; do not link them.
- **Links (WSL build, checked by `claude/v536/links/link536.py`):**
  - `psreal-balmora-delivery-v513-split520-hull536a`: ELF `6151a3edd0efd8fa...`, EBOOT `f379de6cfb7fea02...`, 16,751,808 bytes.
    Its link record differs from 5.35's only in member 183 and the hashes that follow from it.
  - `psreal-balmora-delivery-v513-split520-hull536p`: the same with the measuring allocator `claude/v536/alloc/prof-a`. Never for a package.
- Two lessons for later links: (1) Codex's link wrapper accepts only its own exact command, so changes go into its
  temporary `link.sh` and allocator folder in place; (2) a game receipt with `members` must name
  `parent_receipt_sha256` of the unit that made `before_sha256`. Both are handled in `link536.py` and `build/trees.py`.
- `claude/v536/mods/make.py --test`: with no edits it reproduces 5.35's 341 payload files byte for byte, including both
  `READY` stamps and `package-manifest.json`; with the edits only `collision.lua` and those records differ.
- Emulator tools (temporary copies only, never in a package): `claude/v536/run/go.py` (one run), `report.py` (summary),
  `probe.py` + `probe/` (timers and step scripts), `plans.py` (routes `boarding` and `ride`).
- Runs write to `claude/v536/run/out/NAME/`, console text to `claude/v536/logs/run-NAME.log`. First: `ride-on-1`.

### 2026-12-22 00:15 CST: opus-work, step 2 and 5: ride profile, oar maths, boarding leak

All RPCS3 unless marked otherwise.

- **Ride on hull536a, scope on** (`run/out/ride-on-1`, `run/out/ride-prof-1`, samples `run/prof/ride-prof-1.samples`).
  Open water: 35,189 segments, 0 to 155 Bullet rays, about 1.1-1.6 ms of sweep per move. Motion mean / p95 / max ms:
  seated 3.8 / 7.0 / 13, dock turn 8.7 / 15.6 / 46.9, open 13.6 / 23.9 / 30.9, shoal 14.3 / 41.7 / 72.7,
  rock 12.9 / 31.4 / 86.5, turn 10.4 / 18.2 / 30.7, back 9.6 / 21.0 / 24.1. No doubt, no crowded set.
- **The largest script cost left at the helm is the oar blade maths** (`updateOarRipples`, main thread, every frame):
  9.5 ms seated, 17-24 ms rowing, about nine tenths of the player's whole `onFrame` and most of `lua_sync`.
  Fix written: `core.ps3OarRig` / `core.ps3OarMotion` (`boat/oar/`). Host test (real Lua 5.4.8, both versions of the
  mod's scripts, 108,000 frames, 12 rower and stroke combinations): native and script results equal bit for bit.
  The keys also shrink from 85-131 KB per script to one shared copy of 58-81 KB. Switch: `oar-native-off`.
- **Boarding leak: reproduced and explained** (`run/out/board-1`, link hull536p). Five boardings with a camera cycle:
  live memory 95.7 -> 108.0 MiB, kernel free 20.3 -> 5.0 MiB after three. The growth is animation key data
  (`KeyframeManager::get` below `Animation::play` and `NpcAnimation::updateNpcBase`) and one cloned skeleton per change.
  Cause, from the source: `Animation::setObjectRoot` replaces the skeleton but never clears `mAnimBlendControllers` and
  `mBoneAnimBlendControllers`, maps keyed by references to the old bones. Upstream OpenMW has the same fault, so every
  change between first and third person leaks, with or without boats. Fix: unit `claude-anim-v536-a` (switch
  `old-bones-kept`), link `bones536p` (measuring allocator, never for a package).
- **Emulator bookkeeping:** RPCS3 runs the script worker while the main thread waits for the hand-over, so its whole time
  shows as `lua_start` and `lua_finish` stays 0. Judge the worker by its own time, not by emulator FPS.
- `board-1` lost its raw frame lists to a format error in my probe (fixed); the marks and the memory figures are whole.

### 2026-12-22 01:06 CST: opus-work, step 2, 3, 4 and 7: view files kept, script code shared, vector fields on demand

**Results (RPCS3 unless marked).**
- `board-2` (bones536p, memory marks): kernel free 21.07 MiB before, 21.32 / 22.70 / 22.95 / 22.95 / 20.70 after five boardings.
  Unfixed `board-1`: 20.26, then 16.13 / 11.20 / 5.01 / 3.88 / 2.38. The boarding leak is gone. Cause: an upstream bug,
  `mAnimBlendControllers` and `mBoneAnimBlendControllers` in `MWRender::Animation` keep every old skeleton and its key
  frames alive at each first/third-person change (all releases with smooth transitions on).
- `board-3` (water536a, sampler): boarding 740-796 ms, a view change 621-844 ms, leaving 568-1,131 ms. Of the time under
  `NpcAnimation::setViewMode` 60 % is `KeyframeManager::get` reading files again (forgotten 5 s after the last user), 17 %
  the YAML blending rules. The same reading, on the script thread through `Animation::play` -> `bindClip` (strand534), is
  what made the console's 131-278 ms READY frames with zero rays in 5.34.
- `ride-2` (water536a, sampler): `lua_sync` at the helm 7-10 ms (17-51 before), open water 9.24 fps (6.34), back 16.20
  (7.96). Motion on open water 12.47 ms mean, shoal p95 60 / max 101 ms (57 slides): the 5.5 targets are not met in the
  emulator yet. Script functions on open water: about 15 ms of the worker per frame, 1.4 ms of it in the native sweep.
- Script heap at the Balmora start of the test save, 40 s after the world is up (`run/prof/heap-a-m*.heap`, water536a): no mods 5.17 MiB, boat 6.35,
  inventory 8.75, both 9.95. Function code 788 / 1,307 / 2,060 / 2,579 KiB, one copy of each would be 262 / 691 / 990 /
  1,420. With both mods code plus compiled text is 3,547 KiB; sharing every file and keeping no text leaves 1,675. A rule
  that leaves out files used once would save only 170 KiB more, so every file is shared.
- **19,838 of 45,883 script objects without any mod are vector shorthands** (`v.xy`, `v.x0z1`, ...): 2,659 names for
  the three vector types, each with a function in five tables, a binding and a map entry.

**Physical PS3 (old pulls).** Collector pacing is dropped: `lua_finish` over 767 rows of play without mods (5.28, 5.19) is
0.01 ms at the median and 0.04 at the 90th percentile; the highest two-second row average is 0.75 ms (about 89 ms of waiting over
119 frames, which could be one long frame). The collector's whole-heap frames hide behind rendering.

**Component files can be rebuilt with proof after all.** `claude/v536/build/component.py` compiles any file of
`libcomponents.a` with the recorded flags of `lua_ui/adapter.cpp` (`--size` for the -Os ones). Byte for byte the shipped
object: `luastate.cpp` and `scriptscontainer.cpp` (-O3), `utilpackage.cpp` and `storage.cpp` (-Os).

**Units** (all under `openmw-ps3/artifacts/diagnostics/`)
- `claude-anim-v536-b` `dd8023919cc0`: bones, view files kept for the player, blending rules shared (switches
  `old-bones-kept`, `anim-files-dropped`).
- `claude-hull-v536-d` `11235a1ed800`: hull scope and oar rig. `-e` `e202450921d0`: the same plus shared script code
  (`lua-share-off`; the linker sends `luaL_loadbufferx` and `lua_dump` through it).
- `claude-vector-fields-v536-a` `b26791f326d0` (component member 5): multi-letter vector fields worked out on demand. Host
  test `lua/swizzle/test.sh`: 33,408 names for each of old and new, 66,927 lines of values and error texts identical; heap of
  the package 2,249,488 -> 127,584 bytes on the PC. No switch, because nothing a script can see differs.

**Links:** `water536a` (ELF `65d3b413206d95a6`), `lean536a` (ELF `d98fb8f18a96027c`, EBOOT `b1245dae56ff4c15`, 16,766,320 bytes).

**Host fixtures:** shared script code `lua/host/test.sh` (3 x 618 sandboxes of 206 real files, private against shared,
Lua's own assertions on): identical.

**Running now:** `run/batch_lean.sh` (heap-b-m7, heap-b-m0, board-4, pack-1, pack-0), logs `logs/run-*.log`.

### 2026-12-22 01:26 CST: opus-work, steps 2, 4, 6 and 7: script heap measured, why view changes stayed slow, first inventory numbers

All numbers below: RPCS3, link `lean536a`, 720p Quality. Nothing here has run on a console.

**Script heap, 40 s after the Balmora start** (`claude/v536/run/prof/heap-a-m*.heap` before, `heap-b-m*.heap` now)

| mods | before (`water536a`) | now (`lean536a`) |
|---|---|---|
| none | 5.17 MiB, 47,482 objects | 3.59 MiB, 32,629 objects |
| boat and inventory | 9.95 MiB, 81,578 objects | 7.59 MiB, 61,598 objects |

- So both together cost 4.00 MiB of script heap more than none; it was 4.78 MiB. Plan 6.4 asks for at most 4 MiB above mods off. The inventory window was never opened in these runs, so that target is not proven.
- The compiled copies outside the heap (about 970 KiB with both mods, by the earlier count) should be gone as well. Not measured directly.

**Boarding (`run/out/board-4`)**: memory stays flat (kernel free 21 to 27 MiB over five boardings), the toe-bone warning comes once. But the long frames are hardly shorter: boarding 687-845 ms, each change of view 515-846 ms, leaving 443-482 ms (before: 740-796, 621-844, 568-1,131).
- Why: `NpcAnimation::setViewMode` in the port calls `ResourceSystem::clearCache()` at every change of view, "so the replacement skeleton can reuse their memory". That empties every resource cache, entries in use included. My kept clip files were never found again, and the world code's 60 s retention ("so a view switch and the inventory reuse them", scene v30) never helped a view switch either.
- It also costs memory: whatever is loaded after such a change is read again and kept next to the copy its objects already have. This is in every release since the port got that line, with or without mods, at every first/third person change.
- The world code itself is fine: the port's `GenericObjectCache::update` keeps entries in use even at an expiry of 0 s.
- Fix, not built yet: `claude/v536/npc/view.inc` with `build6.py` (game member 6). At least 14 MiB free: nothing is dropped. Less: only what nobody uses. Switch file `view-cache-cleared` = as before.

**Inventory window with about 270 items (`run/out/pack-1`, plan `pack`)**, frame times:

| phase | mean | 95 % | longest |
|---|---|---|---|
| opening, first time | 2 frames of 1,533 and 2,543 ms | | |
| opening, later | 2 frames of 1,029 to 1,230 ms | | |
| open and idle | 25-32 ms | 34-43 ms | 82-179 ms |
| one scroll step, list | 387-443 ms | 491-689 ms | 579-812 ms |
| one scroll step, grid | 511-573 ms | 637-914 ms | 699-1,285 ms |

- These are far from the targets of plan 6.4 (no frame over 50 ms in use). Next: a profile of the same plan, then plan 6.3.

**Boat contacts**: the four cheaper steps are written (marking in groups of 16 segments, triangles turned four at a time, one engine call for a whole move, no contact report for probes that only ask yes or no, no extra collector step). Not tested or built yet.

### 2026-12-22 01:45 CST: opus-work, steps 3, 4 and 6: cheaper contacts proven on the host, view changes no longer stall, second inventory run

**Units and link** (host build)
- `claude-hull-v536-f` (member 183, `1083a4fb7b94…`): cheaper contacts, one engine call for a whole move. `claude-npcanim-v536-a` (member 6, `c610c8696431…`, control `45486bb5…` reproduced first): a change of view no longer empties every resource cache. Switch file `view-cache-cleared` = as in 5.35.
- Link `sail536a` = anim -b + hull -f + npcanim -a + vector fields -a on 5.35's allocator. ELF `953f94046bfc2e8f…`, EBOOT `816b15fed119…`. Passed `link536.py`'s check.

**Host tests of the new boat code** (host fixture)
- Against Bullet 3.17: 33.6 million segments (9.6 + 24 million, fresh seeds), 0 wrong. 11 deliberately broken versions are all caught (two of them had gone unnoticed; the test was fixed).
- New `collision.lua` against 5.35's: 9 runs equal in all three modes; 14 broken versions caught (one had gone unnoticed; fixed the same way).
- Not rerun yet with the new file: Codex's `helm535/test.py`, `slides534`, `keel`, `voyager`.

**Boarding, five cycles (RPCS3, plan `boarding`), median / 95 % / longest frame in ms**

| cycle | `board-4` (caches emptied) | `board-5` (`sail536a`) |
|---|---|---|
| boarding | 73-99 / 109-239 / 687-845 | 83-124 / 128-457 / 141-478 |
| changing views | 75-88 / 114-162 / 701-960 | 83-100 / 119-151 / 127-209 |
| leaving | 65-71 / 117-143 / 443-482 | 77-89 / 106-158 / 121-198 |

- The stall at every change of view is gone. What is left is the first boarding (478 ms: the rowing clips are read once) and 211-221 ms at the second and third.
- Kernel free in the heartbeats: 26.8 to 30 MiB (median 29.6), against 21.1 to 26 (median 23.1) in `board-4`. So keeping the resources costs no memory, it saves some.

**Inventory with about 270 items (RPCS3, plan `pack`)**
- `pack-0` (`water536a`, the build before the script heap work) **ended with `std::bad_alloc`** in the first list scroll: kernel free fell from 26.4 MiB to 4.4 and a request of 3.4 MB failed. `go.py` returned 0 all the same: only `DONE` and the "problems" line prove that a run finished.
- `pack-1` (`lean536a`) and `pack-2` (`sail536a`) finished, 0 problems.

| phase | `pack-1` mean ms | `pack-2` mean ms |
|---|---|---|
| opening, first / later | 1,533 + 2,543 / 1,029-1,230 | 1,272 + 2,001 / 1,017-1,259 |
| open and idle | 25-32 | 22-23 |
| one scroll step, list | 387-443 | 345-353 |
| one scroll step, grid | 511-573 | 462-495 |

- Differences of about 10 % between the two builds are code layout and noise. The scroll steps are the real problem. The profile of `pack-2` decides what to change.

### 2026-12-22 02:20 CST: opus-work, steps 3 and 6: boat ride with the new contacts, where the inventory's time goes, new UI unit built

**Boat ride `ride-3` (RPCS3, link `sail536a`, `claude/v536/run/out/ride-3/`, 0 problems)** against `ride-2` (link
`water536a`, old contact code). The number of contacts differs between the two, so this is no strict comparison.

| Phase | fps ride-2 / ride-3 | motion ride-2 mean / 95 % / max ms | motion ride-3 mean / 95 % / max ms |
|---|---|---|---|
| on foot | 9.93 / 13.37 | - | - |
| seated | 11.67 / 13.49 | 4.11 / 6.80 / 56.57 | 3.38 / 5.85 / 14.37 |
| turning at the dock | 10.45 / 11.59 | 6.61 / 13.30 / 26.01 | 5.72 / 9.50 / 18.54 |
| open water | 9.24 / 10.91 | 12.47 / 19.86 / 25.46 | 10.66 / 16.20 / 32.71 |
| shoal | 9.43 / 10.38 | 19.55 / 60.34 / 100.95 (57 slides) | 11.90 / 20.64 / 66.15 (7 slides) |
| rock | 15.76 / 19.14 | 9.09 / 20.95 / 99.41 | 6.86 / 13.34 / 65.08 |
| turning at the rock | 16.04 / 18.20 | 6.79 / 13.67 / 20.30 | 6.06 / 10.97 / 23.15 |
| backing out | 16.20 / 18.17 | 6.09 / 10.22 / 27.07 | 4.26 / 7.56 / 11.16 |
| coasting | 10.52 / 21.95 | 23.34 / 48.69 / 64.82 (28 slides) | 2.59 / 5.36 / 10.19 (0 slides) |

Against the targets of plan 5.5 (emulator): contact frames 95 % 20.6 ms (20 wanted), longest 66 ms (50 wanted), open
water 10.7 ms of motion a frame (2 wanted). Open water is the next thing to profile there.

**Where the inventory's time goes (profile of `pack-2`, RPCS3, share of the main thread, inclusive;
`claude/v536/run/prof/{relabel,incl,kids}.py`):**

| | list steps | grid steps | opening |
|---|---|---|---|
| UI changes asked for by scripts, applied by the engine | 77.0 % | 54.0 % | 38.6 % |
| of that, Flex layout | 31.7 % | 33.6 % | 21.5 % |
| of that, reading `grow` and `stretch` from Lua | 20.8 % | 18.6 % | 13.5 % |
| setting properties (nearly all of it reading them from Lua) | 21.6 % | 6.2 % | 6.7 % |
| event handlers and skins of new widgets | 5.8 % | 1.2 % | 2.2 % |
| check for unused keys | 4.0 % | 1.0 % | 1.1 % |
| the scripts themselves | about 11 % | about 14 % | 13.4 % |
| drawing the UI | 5.4 % | 18.3 % | 2.6 % |

So the engine's own `components/lua_ui` is the main cost, not the mod. Three causes, all in upstream code: a window is
laid out again after every widget of it and twice per nested Flex; every property is read through three registry
references and a protected look for `__index`; every widget registers twelve event handlers (48 memory blocks, about
1.9 KB with the allocator's rounding: read from the code, not measured).

**New unit `claude-lua-ui-v536-a`** (members 385-387 and 391-396; sources `claude/v536/ui/`, builder `build_ui.py`).
The nine untouched files rebuild byte for byte first. Classes keep their size and all 45 checked offsets, so files
compiled with the old headers stay valid.
- A layout pass that changed nothing is not repeated while its inputs are the same. The passes that remain are
  upstream's, in upstream's order.
- Properties of plain tables are read directly. Tables with a metatable, and values of a wrong type, go to the upstream
  code (same error text).
- Events come from MyGUI's virtual functions instead of handlers.
- Switch files: `lua-ui-original` (everything as upstream), `lua-ui-verify` (does what it would leave out, uses the
  upstream result, compares a fingerprint of all coordinates, visibility and text sizes, logs `LUAUI_VERIFY`).
- Known difference: a script that changes `external` in place, and updates neither that widget nor what it is in, sees
  the change at the next update of one of the two instead of at any update in the window.

Link `panes536a` (`claude/v536/links/run_panes.sh`) is being made. Next: `pack-3` (timing, profiled) and `pack-4`
(`lua-ui-verify`).

### 2026-12-22 03:08 CST: opus-work, step 6: inventory twice as light in use, an engine fault behind its errors found, less memory for windows

All emulator figures are RPCS3, all tests marked "host" are fixtures on the PC. Nothing here has run on the console.

**Inventory with 270-286 items on `panes536a` (run `pack-3`, `claude/v536/run/out/pack-3/`, profiled, 0 problems; `pack-2`
is the build before it, a different EBOOT, so differences under about 10 % mean nothing):**

| frame, mean ms | `pack-2` | `pack-3` |
|---|---|---|
| opening, first | 1,272 + 2,001 | 2,045 + 719 + 231 |
| opening, later | 1,017-1,259 | 1,088-1,212 |
| open and idle | 22-23 | 25-27 |
| one scroll step, list (9 rows a frame) | 345-353 | 197-223 |
| one scroll step, grid | 462-495 | 321-389 |
| closing, mean / longest | 79-94 / 375-395 | 100-140 / 274-317 |

- `pack-4` and `pack-4v` never started: the launcher allows 900 s in all, so `go.py --limit` may be 700 at most.
- `browse-v1` (`lua-ui-verify`, new plan `browse`): 3,700,000 checks, 0 differences over opening, idling and 60 list
  steps. The run then stopped on the fault described next, so grid, long jumps, closing and a second opening were not
  covered. A new verify run follows.

**Engine fault behind "Object is not available: 0x..." (reproduced in RPCS3; the same error is in the owner's console log
of 5.31, 6 times).** OpenMW 0.51 keeps an item's number when it is picked up; the spent original stays in its cell with
count 0. Whenever the port's cell parking reads a cell's saved state back, the spent original is registered again and
takes the number over; when the cell is parked once more that object is destroyed and the number goes with it. A script
that holds the item from the bag then fails. Codex's 5.32 "satchel" change (forget the table at each opening) hides part
of it only. `browse-v1`: item 0x107464a, cell "Bitter Coast Region (-3, -8)" parked just before the error.
- New unit `claude-registry-v536-a` (game member 244, `claude/v536/registry/build244.py`, 5.35's object reproduced first):
  a spent reference (count 0) no longer takes a number from a live object. Switch file `registry-spent-wins`: as before.
- Side observation: that cell is read back 3-5 times a run, every other cell once. Some lookup keeps asking for it. Not
  looked into.

**UI vertex memory.** MyGUI reserves 96 vertices for an image and 192 or more for a text and the port allocated all of
them: 6.8 MB of main memory with the item grid open, 2.8-3.5 MB with the list (`OPENMW_PS3_WP1444_UI_BUFFERS` lines of
`pack-3`). An image needs 6.
- New unit `claude-ui-buffers-v536-a` (component 359, `claude/v536/uibuf/build359.py`): vertices are written into one
  shared scratch buffer and only those drawn are kept. Destroying a buffer no longer searches a list of 2,000 (11.8 % of
  a grid step). Switch file `ui-buffers-original`.
- New unit `claude-ui-bridge-v536-a` (component 437, `claude/v536/bridge/build437.py`): an exact index instead of a walk
  through 640 remembered batches for every new or changed one (8.1 % of a grid step). The existing switch file
  `hud-hints-off` gives the walk back. Host test against 5.35's code on random windows (`host_test.py`): every draw gets
  its own vertices, nothing leaks, 12 broken versions caught.

**Audit of Codex's `bridge535` (direct upload of UI vertices), read from the machine code:** the video-memory pointer only
reaches `memcpy`, in blocks of 1,664 bytes on 128-byte boundaries, and that `memcpy` takes the routine the port has long
used for video memory (aligned 8-byte moves, single bytes at the end). No load from video memory, no misaligned store. It
stays on; its switch file `bridge535-original` goes into the README. Evidence class: code reading.

**Boat.** The boat's own chest and lantern follow one frame behind and lie across its stern at speed, so at every step
some checks hit them, went back to the script and were cast again. They are now left out of the native check, exactly
where `cargo-ray.lua` would skip them. Unit `claude-hull-v536-g`. Host: 0 wrong answers in 11 million segments, 11 broken
versions caught; Lua solver against 5.35's in the same random worlds, 6 seeds, modes full / cull / own / off: every
answer equal. Codex's `helm535` fixture passed with the new `collision.lua` earlier tonight (4 modes, 63 cases each).

**All nine `lua_ui` files and four `lua` files rebuild byte for byte** from the recorded flags of `lua_ui/adapter.cpp`
(`claude/v536/build/component.py`); `textedit` and `window` also need the recorded `-ffile-prefix-map` for MyGUI's headers.

Link `stow536a` = `panes536a` with hull -g and the three new units (`claude/v536/links/run_stow.sh`): ELF
`3e0db39397fc50e8...`, EBOOT `c7d33bed58f122a1...`, 16,789,856 bytes; passes `link536.py`'s check.

### 2026-12-22 03:31 CST: opus-work, step 6: the window code checked in full, and the inventory's own scripts trimmed

**Correction to the entry of 03:08:** "twice as light in use" was too much. By its own table a list step got about 40 %
shorter and a grid step about 30 %.

**RPCS3, `browse-v2` (`stow536a`, switch `lua-ui-verify`):** the complete plan, 55 steps, two openings, list and grid,
single steps and page jumps. **9.4 million checks, 0 differences**, 0 problems. The invalid item that stopped `browse-v1`
no longer appears (`claude-registry-v536-a`).

**RPCS3, `browse-1` (same build, 5.35's scripts), measured while it ran:**
- UI vertex memory (`UI_BUFFERS` lines, before -> now): grid open 5.09 -> 0.38 MB, list open 2.79 -> 0.41 MB, window
  closed 0.13 -> 0.014 MB.
- UI batches: grid about 718 visited a frame, 616-624 inside the window; list 344 and 252. The cache of 640 batches never
  threw one out (`geometry_evicted=0`), but the grid is close to the limit.

**The scripts, edited for the first time** (`claude/v536/mods/edit_inventory.py`; every edit names 5.35's text once):

| file | change |
|---|---|
| `uitoolkit/components/scroll_bar.lua` | the handle is an element of its own; a scroll step rebuilt the whole bar, about 30 widgets |
| `inventoryextenderredone/toolkit/inventory.lua` | an item row gets its functions when somebody asks for one (17 closures a row before); the sort reads an item's id once instead of building the text at each comparison |
| `.../toolkit/item_table.lua` | a column's function is asked once per row and sort |
| `.../util/helpers.lua` | name and value of a new row with one look at its record |
| `uitoolkit/components/item_grid.lua` | icons across worked out once a step |

**RPCS3, one pair on one build, with the profiler on (mean frame, ms; `browse-1` 5.35's scripts, `browse-3` edited):**

| | cycle 1 | cycle 2 |
|---|---|---|
| list, one row a frame | 81.9 -> 61.0 | 75.4 -> 67.8 |
| grid, one row every other frame | 157.7 -> 115.9 | 135.9 -> 123.4 |
| whole pack in 12 frames, list | 344 -> 344 | 337 -> 488 |
| whole pack in 12 frames, grid | 309 -> 333 | 399 -> 273 |
| opening, all long frames together | 3,181 -> 2,984 | 1,787 -> 1,672 |

My host tests ran on the same PC during part of `browse-3`, so single figures of its second cycle are unreliable; a clean
comparison follows. Page jumps are not faster: they are made of new rows.

**Host fixture** (`claude/v536/mods/host`, plain Lua 5.4.8): old and new code side by side on random items, with row data
modifiers, 11 columns in both directions, all icon places, the scroll bar with all its events under a stand-in for the
window system, and the tooltip code. All equal; 29 of 29 deliberately broken versions are noticed.

**Further edits written and host-tested, not run yet:** a tooltip that shows was measured and updated at every frame (likely
the idle cost seen on the console, 4.1 ms against 0.6 for the stock window); now only when it moves or changes. Every grid
step and every move of the selection also updated the whole grid; now only the highlight. Six places that asked for a new
texture record at every call use the shared one.

**Plan 6.3 item 4 (a script on every container): not worth a change.** The heap census of Balmora holds no live instance of
`container.lua`; a loaded one costs about 2 KB, and the engine unloads those of inactive cells by itself.

### 2026-12-22 04:23 CST: opus-work, New link moor536a; ride, boarding, pictures; one visible fault found and fixed

**Link `moor536a`** (5.35's allocator, all units so far plus four new ones). Class: built and host-tested; emulator runs below.
New units, each on 5.35's reproduced object:
- `claude-openal-v536-a`: 16-bit WAV files with a text tag are read directly. Before, FFmpeg read them and searched up to 128 KB for hidden MP3/DTS data; that was the 78-88 ms spike in the emulator when the hull first touched something. Host: 1,160 real files (91 more take the short way, samples equal to FFmpeg's) and 500 made-up ones, 0 wrong (`sound/test.py`). No switch: the samples are the same.
- `claude-vfs-read-v536-b`: scripts read a whole file in one block of the exact size, not through a doubling string buffer (5.34 failed to allocate such a buffer of 65,537 bytes on the console). Host: 6,000 files, 3 kinds of streams.
- `claude-helm-v536-a`, `claude-hull-v536-h`: Codex's motion-controller look on the boat has an off switch, `helm-look-original`. Host: off = 5.35, on = 5.34 over 4 million calls each; Codex's own fixture passes. I read this feature for the GEM rule: it adds no GEM call, only one shared number per frame.
- Mod files: the seven boat sounds lost their text tag and 1-2 s of digital silence (3.06 -> 1.63 MB, every kept sample unchanged).

**Ride (RPCS3, `ride-4`, link `stow536a`)**, motion ms mean / 95 % / longest: open water 6.25 / 9.02 / 10.7 (before 10.66 / 16.2 / 32.7), shoal 7.99 / 13.4 / 38.2, rock 6.50 / 15.7 / 40.3. Bullet rays in open water 479 of 67,728 -> 21 of 99,354: the boat's own chest and lantern were being hit. The PC was slower in that run and my own file search and host tests overlapped its start and the start of `board-6`; treat the milliseconds as rough.

**Boarding (RPCS3, `board-6`)**: kernel free 35.8-38.3 MiB, flat over five cycles; longest frame boarding 141-343 ms (343 only the first time), changing views 138-258, leaving 147-207 (5.35-like caches: 687-960).

**The emulator's own settings script was not the released one.** It builds every settings page of every mod at start; the released one builds a page when it is shown. So all emulator memory figures with mods before run `look-535` are too high, also Codex's 26.51 MiB for both mods, and the 8 MiB step of the new UI layout code cannot be promised for the console. `run/go.py` now lays the released engine scripts over the test folder; `run/fixture_diff.py` lists what else differs.

**Pictures (RPCS3, 12 each, 5.35 against the new build)**: they found a real fault of mine. With an item selected in the grid, the grey highlight lay over the icon, not under it. Cause: I had stopped updating the whole grid when the highlight moves, and the engine draws an updated image last. Now the highlight is updated before everything else of that frame (`toolkit.lua: queueUpdateFirst`). Pictures `look-535` / `look-537`: the window is the same in all eleven; what differs is the world showing through. The host test of the grid now compares the drawing order too (8 seeds, 5 broken versions, all noticed); its first version missed the fault because it compared `3` with `3.0`.

**Dropped:** more trimming of the boat's per-frame scripts (cargo, lights, wake): every check in them matters and each is worth about 0.3 ms of a parallel thread on the console (estimate).

### 2026-12-22 04:42 CST: opus-work, steps 5, 6 and 9: both functions checks run with real buttons, package driver, scene unit

- **Real buttons in the emulator.** RPCS3 ignored the virtual gamepad because `Background input enabled` was off in its
  `config.yml`. `go.py --pad` turns it on for the run and back off afterwards. Nothing of this is in a package.
- **Inventory by its buttons** (plan `uses`, 106 steps, 28 pictures, mask 7, RPCS3): `uses-535` (5.35) and `uses-536`
  (`moor536a`) both reached DONE with 0 problems. Open, select, equip weapon / armour / amulet, categories, pick up, tabs,
  a chest with its "how many" dialog, a merchant, selling: all work on both. 51 of 67 text lines are equal in place. Every
  difference comes from two causes: the order of items with equal sort keys (5.35 flips between two orders by itself), and
  one Triangle press of 0.15 s that 5.35 missed at its low frame rate. Presses are 0.35 s now; both runs are repeated as
  `uses-535b` and `uses-536b`.
- **Memory in those two runs** (heartbeat lines, `python -B claude/v536/run/heap.py uses-535 uses-536`, RPCS3 with the
  stock settings script, so the absolute figures are higher than on the console):

  | | 5.35 | moor536a |
  |---|---|---|
  | kernel free, first in play | 43.45 | 50.57 |
  | kernel free, least | 24.20 | 42.88 |
  | kernel free, at the end | 30.45 | 44.07 |
  | heap arena, most | 101.14 | 86.14 |

  (MiB.) 5.35 loses 19 MiB from the first opening to the merchant, the new build 8.
- **Boat camera and controls** (plan `helm`, 77 steps, 16 pictures, right stick, R3, L3, Circle, Start, Cross; RPCS3):
  `helm-535` DONE, 0 problems. In all three views of 5.35 the right stick turns the view a full circle both ways and
  reaches both pitch limits (chase -0.65..1.20, the others -1.50..1.50), holding R3 centres it, R3 cycles the views, the
  hull does not turn while looking, and seat, view and direction survive save and load aboard. **Fault in my plan, not in
  the game:** after placing a boat my test drive stayed on with no throttle, so the left stick did nothing until the
  save was loaded (after that it rowed). Fixed in `probe/P536Player.lua`; `helm-535b` repeats it.
- New plan `row`: pictures in mid-stroke in all three views (forward, turning, reversing; first person also level and
  looking at the hands), because the resting picture in first person shows neither hands nor oars.
- **Host checks:** oar maths again after the race cache (`boat/oar/test.sh 4000 4`): 4 seeds x 48,000 frames equal.
  Inventory grid test with the corrected overlap check: 4 seeds equal; `mods/host/mutants.py grid`: 5 of 5 broken versions
  noticed (all tests together: 34).
- **Package driver** `claude/v536/release/package536.py LABEL RUN_SCRIPT [--dry]`: takes 5.35's staged folders in the same
  order, adds the edited mod files, the link's `EBOOT.BIN` and `eh-tables.bin`, and refuses any other difference from
  5.35's list of 1,216 files. Dry run with `moor536a`: 5.35 plus exactly the 26 edited mod files. No package made yet.
- **Plan item F-0 (scene census shipped switched on), decided and built, not linked yet.** An update cannot delete a file
  on the console, so removing `config/ordinary-census` from the package would not switch it off for the owner. The new
  scene unit `DIAG/claude-scene-v536-a` (object `30a28364...`, builder `claude/v536/scene/build233.py`, which first
  reproduces Codex's shipped object `1432d8c7...`) asks for `config/ordinary-census-on` instead; the old file does
  nothing. Estimate 0.2-0.3 ms a frame in towns on the console, not measured.
- **First boarding, read from `board-6`'s log:** two clips of about 610 KB are fetched at the first use of each view
  (`xbase_anim.1st/xRowing.kf`, `xbase_anim/xRowing.kf`): 146 and 166 ms of the two longest frames (RPCS3). Later boardings
  have none. An idea for reading them ahead in the engine's own work queue near a boat is noted; plan `first` profiles it.
- Animation keys counted over the owner's archives and the boat mod (`claude/v536/keys/count.py`): keys equal to both
  neighbours are 2.29 of 41.99 MiB in all 180 files. In the files that are loaded in play it is about 0.4 MiB
  (`xbase_anim.1st.kf` 378 KiB, 25 %); in the boat's first-person clip 292 of 590 KiB. Small; a candidate for later.

### 2026-12-22 05:05 CST: opus-work, steps 3 to 6: boat controls verified with real buttons, first boarding explained, key-frame reader, fourth inventory version

**Boat, function check with a virtual DualShock (RPCS3, function runs, not timed).** `helm-536` (`moor536a`): DONE, 77 steps, no error. All three views: a full turn both ways, pitch limits reached, hold R3 centres. Left stick rows (333 units), steers (0.88 rad) and reverses (91), and turns on the spot (0.95 rad). Rowing never moves the view against the hull (0.00 rad drift), looking never turns the hull, views change while rowing, cruise goes on and off, inventory and main menu open and close aboard, save and load aboard keep seat, view and direction, leaving and boarding again work. 5.35 (`helm-535`): the same where its run was valid (its left-stick rows were void because of my probe). `row-536` / `row-535`: 35 pictures in mid-stroke each; chase and native views alike. **First person, both builds:** at rest pitch the hands and oars are outside the picture; they show when looking down or aside. That is 5.35's look, not changed. `row-535` lost step after picture 20 (slow frames made the held R3 a short press), so its later pictures do not count.

**First boarding, profiled (`first-1`, RPCS3, sampler on).** Against the second boarding of the same run the script worker did 211 more samples (about 1.3 ms each); 118 of them are `KeyframeManager::get`, almost all of that reading the 610 KB `xrowing.kf` four to sixteen bytes at a time (files over 256 KB skip the port's in-memory reader), and before that the whole file once more for a checksum that only meshes use. The main thread did 62 more for the first body parts of the third-person view.

**New, built, not linked yet:** `claude-nif-keys-v536-a` (component member 89, shipped object reproduced first): a key-frame track is one read into its final place. `claude-nif-reader-v536-a` (member 92, on top of v412, linked object reproduced first): no checksum pass over `.kf` files. Host test `keys/test.py`: old against new reader on 60,000 random tracks per seed, broken files included, 4 seeds: every bit equal. Both help every animation file, not only the boat's.

**Inventory scripts, fourth version** (`mods/edit_inventory.py`; 13 script files, `player.lua` new among them). `browse-4` (`moor536a`, sampler on) showed what is left: a category change asks every item for up to 17 filters, and every equip or drop reads about 16 values per item again. Now an item's kind is asked once per record, a category button is made again only when its state changed, and a row's record values are read once per item while the window is open (items with a soul always anew). Host tests: `category_test.lua` (new) 6 seeds, 2,400 frames each: same buttons, category and rows; questions to the engine 98 % fewer, widgets made 53 % fewer. `inventory_test.lua` now refreshes the open window with changed counts, souls, equipment and items: 12 seeds equal, record reads per refresh -78 %. 37 broken versions noticed; two that cannot change anything were taken out, and the test's weights got more decimals because one was missed at first.

### 2026-12-22 05:22 CST: opus-work, berth536a verified, 5.35's window compared with itself, hidden item lists

**Link `berth536a`** (all my units so far, no profiling allocator). Its check first stopped on my own expectation: a link's record names the scene
object in two places, and I had allowed only one. Corrected in `links/link536.py`, still exact. Result: 5.35's record plus exactly my 14 units.
ELF `0cf467d9947ff729…`, EBOOT `6453ececb85a6036…`, 16,793,424 bytes. Log `claude/v536/logs/link-berth536a.log`.

**Key-frame reader (host fixture).** 8 seeds x 60,000 random tracks (about 4.8 million keys and 8,400 damaged files a seed): every answer equal to the
shipped reader. 11 of 11 deliberately broken versions noticed (9 by the comparison, 2 refused by the compiler). Log `claude/v536/logs/keys-host.log`.

**5.35 against itself (RPCS3, `uses-535` and `uses-535b`, real button presses).** 34 of 67 dump lines are equal in place. The order of items that sort
equal differs between two runs of the same 5.35 build, and with longer presses Triangle clears the selection in 5.35 too. So neither is a change of 5.36.
Memory in the same runs (kernel free, MiB, first / least / end): `uses-535` 43.5 / 24.2 / 30.5, `uses-535b` 45.0 / 29.0 / 33.5, `uses-536` (link `moor536a`)
50.6 / 42.9 / 44.1. One run each, emulator only.

**`helm-535b` (RPCS3).** Covers steps 1 to 48 (rowing with the left stick and cruise, which my first run of 5.35 had missed). It then stayed in the paused
inventory window: 5.35 needs longer than my script's 3 s pause to open the window with the full pack, so the closing press fell into the opening. My
script's limit, not a fault to fix; 5.36 passed the same steps in `helm-536`.

**Found in the profile of the first opening (`browse-4`, RPCS3): the game's own inventory list is still built behind the mod's window.** The mod switches the
game's window off, but the game goes on making one icon with its parts for every item at each change of the pack: 12 % of the first three frames of an
opening with 240 items (about 0.28 s of 3.0 s with the sampler on), and the widgets stay in memory. The same happens to a container's or a merchant's list.
New units `claude-hidden-list-v536-a` (game member 106, `itemview.cpp`, object `96f1e8b3b37a493a…`) and `claude-windows-v536-a` (member 56, object
`81778a8bf1384692…`): a list in a window that a script has switched off keeps its item model and its numbers and has no widgets; it is built when the window
is switched on again. A switched-off window cannot be shown (`WindowBase::setVisible`), and buttons never reach a hidden window (`controllermanager.cpp:266`,
`:379`). Before the change both shipped objects were rebuilt byte for byte. Switch file `config/hidden-lists-built` brings the old way back.
Builder `claude/v536/hidden/build.py`. Gain not measured yet. Link `cabin536a` = `berth536a` plus these two (running).

### 2026-12-22 05:33 CST: opus-work, cabin536a verified, 5.36's window against 5.35's, the side the buttons start on

**Link `cabin536a`** = `berth536a` plus `claude-hidden-list-v536-a` and `claude-windows-v536-a`: verified, 5.35's record plus exactly my 16 units.
ELF `3b2ded1fb1b437aa…`, EBOOT `1132d740f0807bb2…`, 16,793,840 bytes. Candidate for the package.

**Window check with real button presses (RPCS3), `uses-535b` (5.35) against `uses-536b` (`berth536a`, fourth inventory version):** both finished 106 steps
without a problem. All 40 lines of the player's own inventory are equal, the checksum over the whole list included (list, categories, equip, favourite, pick up,
tabs, reopen). Pictures 1 to 10 are the same but for picture noise; later ones differ in the sky behind the window and in the order of three items of the same
type and name, which has no fixed order in 5.35 either. Memory, kernel free first / least / end: 45.0 / 29.0 / 33.5 MiB (5.35) and 50.8 / 42.2 / 44.8 MiB (5.36).
One run each, emulator only.

**Fault found, in 5.35 as well: the buttons start on a random side at a chest or a merchant.** The engine hands the windows of a mode to the scripts as a table
of names (`uibindings.cpp:282`), and `ui.lua:118` opens them in the order of `pairs`, which changes with every start of the game; the window opened last gets the
buttons. In `uses-535b` they started on the player's side at the chest and on the merchant's side in barter, in the three other runs the other way round. So on
the console Cross could move your own item into a chest where it took one out the day before. Changed in `ui/windowmanager.lua` (fifth inventory version): start
where the game's own menus start (`WindowManager::pushGuiMode`), at a chest on its side, at a merchant on yours. Select switches sides as before. 28 mod files
differ from 5.35 now. To be checked with the new plan `sides`, several starts.

**5.35 at the helm, second run (`helm-535b`)** against `helm-536`: same limits, same views, rowing, turning, reverse and cruise in both. In 5.35's slow frames the
boat covers less way in the same time (126 against 333 units in the first 4 s), because the game caps the time step of a slow frame at 0.1 s; so more frames at the
helm also mean the boat reaches its proper speed.

**First boarding, memory (`first-1`, RPCS3):** kernel free 49.1 MiB before, 47.8 at the lowest while boarding, 49.6 after leaving: no step is left behind.
Target of 5.7 (under 1.5 MiB) met in the emulator.

### 2026-12-22 05:51 CST: opus-work, Hidden item list, sides of the buttons, crew functions, boats side by side

Evidence class: RPCS3 (function runs with a virtual gamepad, no frame times) and host.

- **Window check on `cabin536a` with the fifth script version** (`run/out/uses-536c`, 106 steps, exit 0, no Lua error): all 67
  text dumps equal `uses-536b`. Against `uses-535` (5.35, a start where the buttons happened to be on the same sides):
  rows, counts, gold, load, worn and held items equal at the chest and at the merchant; only the order of items with equal
  sort keys differs, which 5.35 itself changes from one dump to the next, and the one 0.15 s press that 5.35 missed.
  `FOCUS Container >InventoryExtender:Container`, `FOCUS Barter >InventoryExtender:Inventory`: the buttons start on the
  chest's side and on the player's side, every time, instead of a side that changed with every start of the game.
- **The game's own hidden item list costs nothing any more** (same plan, same pack of 286 rows; RPCS3, MiB):

  | run | kernel free, least | kernel free, end | arena, most | used, most |
  |---|---|---|---|---|
  | `uses-535` (5.35) | 24.20 | 30.45 | 101.14 | 91.12 |
  | `uses-535b` (5.35) | 29.01 | 33.51 | 98.02 | 86.78 |
  | `uses-536b` (without the hidden-list units) | 42.20 | 44.76 | 86.02 | 76.41 |
  | `uses-536c` (`cabin536a`) | 46.26 | 48.88 | 82.02 | 71.95 |

- **Crew, cargo, lantern, boat menu** (`run/out/crew-536` on `berth536a`, pictures in `shots`): a guard comes aboard, sits
  down and rows with the player in all three views; standing up leaves the guard standing in the boat; the chest hides and
  comes back; the boat menu opens with its main, light and towing parts. The run stopped at step 37 of 76: my own test
  sent one key and the menu stayed open (towing in that direction was refused beside the ship), so the world stayed
  paused. I ended that emulator process and changed the test: it tries all four directions and then closes the menu. To be
  repeated. No fault of the mod.
- **All boats** (`run/out/fleet-536`): gondola and canoe done, then my test asked for a record that does not exist
  (`wc_boat_dunmer`; it is `WC_DunmerRowboat`). Fixed, to be repeated on the next link.
- **A boat beside another one is expensive.** The canoe's collision mesh has 3,150 triangles (the gondola 1,131, the other
  boats a few hundred), and the box around a hull that points anywhere but along an axis is far larger than the hull. In
  `fleet-536` the canoe beside the gondola took 6.65 ms a move (median), 21.70 (95 %), 75.57 (longest). The hull check is
  being changed to a box turned with the boat, groups of sixteen triangles, and an allowance that follows the direction of
  the move (`claude-hull-v536-i`). It stays exact; benchmark in `boat/dense/` with Bullet's own mesh search (PC, microseconds):

  | hull beside mesh, gap | version h: collect once a move / mark per step | version i |
  |---|---|---|
  | gondola beside canoe, touching | 225 / 35.5 | 164 / 26.5 |
  | gondola beside canoe, 8 units | 234 / 17.7 | 76 / 3.1 |
  | gondola beside canoe, 30 units | 249 / 19.3 | 0.5 / 0.1 |
  | gondola beside gondola, touching | 54 / 6.2 | 6.4 / 2.9 |
  | gondola beside gondola, 8 units | 56 / 3.5 | 5.0 / 0.5 |
  | canoe beside canoe, touching | 238 / 34.6 | 131 / 21.5 |
  | canoe beside canoe, 8 units | 218 / 14.2 | 52 / 2.9 |

  Host proof so far: 24 million segments, 0 wrong answers (`logs/hull-i-test-more.log`). After that I tightened the
  margins once more; the proof is repeated on the final text before the unit is built.
- **Audits of all 16 units of `cabin536a`** (machine code): no new large stack frame; the two user-interface units use
  exactly the same kinds of loads from video memory, function by function, as 5.35's.
- Correction to the 05:22 entry: in `helm-535b` the window was opened with the save's own pack, not with the filled one.
- Codex's older boat fixtures (`slides534`, `keel`, `voyager`) are pinned to the 5.33 archive and earlier texts of
  `collision.lua`; the current one, `helm535`, passes in all modes. My `boat/lua/test.py` covers what the older ones covered.

### 2026-12-22 05:59 CST: opus-work, Boat check -i proven and built, first boarding and first opening measured

Evidence class: host proof and RPCS3 profile runs (sampler beside the game).

- **`claude-hull-v536-i` built** (member 183, object `b22688010b9a1a2f469bc60b74219ab3d82c33e03ea9e159bde5b294a2d3c864`): the box of a set is
  turned with the boat; triangles lie in groups of sixteen, each with a box of its own; the allowance for a step follows
  the direction of the move instead of growing on all sides; the room for the next steps follows the distance and the turn
  that the boat means to go. Every segment stays at least 1 unit inside the area of its set, and the boxes of objects and
  child shapes are widened by what Bullet may accept beyond a triangle's edge, so nothing rests on rounding.
- **Proof on the final text** (`logs/hull-i-test-more-2.log`): 27 million segments in random worlds of real Bullet shapes (fresh
  seeds, a cap of 48 triangles, sets without any room, turns up to 1 radian, wrong announcements), 0 wrong answers. All 23
  broken versions are noticed (two of them only after I made them worse: `arealess` with 12 units, `inside` with 60).
  `boat/lua/test.py 200000 6`: every answer equal, 14 of 14 broken scripts noticed. Codex's `helm535` fixture: PASS in all
  four modes, 63 cases each.
- **First boarding with the new key-frame reader** (`first-2` on `cabin536a`): `KeyframeManager::get` 21 of 3,465 samples of the
  script thread during the first boarding (0.61 %), before 118 of 3,712 (3.18 %, `first-1`). Boat update during the boarding, longest:
  46.0 ms, before 198.4. Longest frame 220 ms, before 373 (the PC was less busy this time, so the frame times of the two
  runs do not compare exactly).
- **First opening of the window with the hidden-list units** (`browse-5` on `cabin536a` against `browse-4` on `moor536a`, 240 items added):
  frames 1,474 + 646 + 166 ms, before 1,985 + 729 + 270; second opening 529 + 463 + 176, before 798 + 477 + 189; longest
  frame of a category change 409 ms, before 691; after wearing or dropping something 216 ms, before 778. These are
  emulator times with the sampler on; the script part of a frame takes the console roughly a third of them (estimate).
  In a category change 71 % of the main thread is the window's work: 28 % updating, 20 % making and 19 % the scripts. What is
  left would need rows that are filled again instead of made again; not in 5.36.
- The rowing files still log their missing toe bones, twice per file and session instead of at every boarding.
- Physics outdoors costs 20-40 ms a frame in the emulator and 0.3-2.5 ms on the console (phase tables of the 5.28 and 5.34 pulls).
  No work for 5.37.
- Next link: `davit536a` (`links/run_davit.sh`, log `logs/slot-davit536a.log`), `cabin536a` with hull -i in place of -h. Its runs are listed in
  `run/queue-davit.txt`, worked through by `run/queue.sh` (results `logs/queue.log`); it waits for the file `logs/go-davit`.

### 2026-12-22 06:11 CST: opus-work, Finding: people fall out of the stored path for good when more than 64 meshes move

Evidence class: physical PS3 (old pull `20261221-210125Z`, 5.28 without mods) and source reading. Nothing built yet.

**Why people get expensive in crowds on the console (plan F-2 / F-3, Codex's `late531` question).** In the first 61,000 frames of
that session nearby people are redrawn from their stored packets (`pose_near` at least as large as `flat_near`, followers skipped
90 %). From frame 61,400 on, in Mournhold-like places with 4 to 9 people, `pose_near` is 0 and followers skipped 10 % for the
rest of the session; the draws a frame go from 25 to 100 and their cost from 5.5 to 16.5 ms.

- A person near the player has about 8.6 skinned meshes (31.1 refreshed meshes a frame with 3.6 near visits). The skinning code
  takes at most **64 pose refreshes a frame** (`claudePoseQueue[64]`, skin v4) and refuses the rest.
- `RetainedActor::renewPose` counts refusals: **after twelve the group is never refreshed again** (`poseable = false`) until the
  character is rebuilt. Eight people are enough: the ones refused fall back to the ordinary path for good, the total drops
  below 64, no refusal is seen any more. That is the pattern in the log: 128 or more refusals in the report at frame 61,438, none after.
- Fix to try: a longer queue, and a full queue is no reason to give up on a person. Three units: skinning (component 57),
  resource sink (438), scene (233). Behind a switch, checked with a crowd in the emulator (same logic there) by counters,
  pictures and `pose-busy-test`. If it passes before the package is built it goes into 5.36 (plan section 10, step 9), else 5.37.

### 2026-12-22 06:19 CST: opus-work, Ride comparison: boat motion 95-139 ms before, 3-9 ms now (emulator, on/off/off/on and 5.35)

Evidence class: RPCS3 (no sampler, nothing else running on the PC), 720p, plan `ride`, both mods on. Runs `ride-a1`, `ride-b1`,
`ride-b2`, `ride-a2` on `davit536a` in the order on, off, off, on (switch `hull-scope-off`), then `ride-o1` = 5.35 as released.
Folders: `claude/v536/run/out/ride-*`. All five: DONE, no Lua problem. Table: `python -B claude/v536/run/ridecmp.py ride-a1 ride-a2 ride-b1 ride-b2 ride-o1`.

Boat motion a frame in ms, mean (longest), and frames per second:

| part of the ride | 5.36 (two runs) | same EBOOT, switch off (two runs) | 5.35 as released |
|---|---|---|---|
| turning beside the dock | 5.4 and 4.6 (47, 14); 10.2 and 11.1 fps | 97.5 and 100.5 (669, 553); 6.2 and 5.8 fps | 94.8 (622); 6.2 fps |
| open water | 4.9 and 4.9 (11, 21); 9.7 and 10.1 fps | 95.8 and 112.3 (128, 186); 6.2 and 5.1 fps | 99.2 (150); 5.6 fps |
| shoal | 8.7 and 5.9 (50, 24); 10.6 and 8.7 fps | 116.5 and 121.2 (714, 1191); 5.4 and 5.5 fps | 106.6 (685); 5.5 fps |
| rock | 4.9 and 5.1 (29, 43); 19.4 and 18.8 fps | 103.8 and 109.4 (983, 973); 6.9 and 6.7 fps | 99.8 (851); 6.3 fps |
| turning at the rock | 3.9 and 4.0 (15, 12); 21.3 and 22.1 fps | 128.8 and 116.1 (1041, 509); 6.0 and 6.6 fps | 139.0 (507); 5.0 fps |
| backing out | 3.6 and 3.2 (14, 11); 21.1 and 22.7 fps | 35.0 and 32.7 (86, 80); 14.2 and 15.4 fps | 34.5 (63); 12.1 fps |
| drifting | 3.1 and 2.5 (6, 7); 21.7 and 25.5 fps | 48.0 and 58.1 (73, 100); 12.0 and 10.7 fps | 50.0 (80); 9.9 fps |

- Against plan 5.5: near-shore mean is at or a little over the 5 ms line, no contact frame over 50 ms (longest 49.7), 95 % at most 22.3
  (target 20: missed in one of two runs, in the shoal). Open water 4.9 ms instead of 2: what is left is script work (oars, wake,
  cruise), not collision; seated and standing still already costs 3.6 to 4.6 ms in the emulator.
- Riding is now as fast as sitting in the boat: 10 to 11 fps against 8 to 11 in the same stretch.

### 2026-12-22 06:42 CST: opus-work, People in crowds: other console logs contradict the simple explanation; 21 places in the emulator show no loss

Corrects the entry of 06:11. The full queue of 64 meshes is only a part of it, and the total loss is still unexplained.

**Physical PS3, older pulls (read only).**
- `20261220-213540Z`, `20261220-234823Z` and `20261221-030350Z` have windows with 51 to 60 refreshed meshes a frame on average, so single frames certainly reached the limit of 64 there. Refusals are 0.1 to 0.7 a frame. Nearby people are still renewed in all of them.
- Only the 5.28 pull `20261221-210125Z` shows nearby people that are never renewed again. The first refusals (128 to 153) are in the window that ends at frame 61,438, together with 9 newly built people and no loading picture. The second batch (105 to 210) is in the window up to 66,829 with 12 newly built people. After that nobody was built any more, and the 5 people near the player from 77,306 to the end were never renewed: 1.6 ms a frame of culling for them plus their ordinary drawing.
- The counters are whole tenths a frame, so up to 25 refusals in a window do not show.
- People are given up for good after twelve refusals, also when these are far apart: the count only goes down by one in 64 frames.

**RPCS3 (class: emulator).** `crowd-1` (`davit536a`, 6 places) and `tour-1` (`crowd536a`, which also counts the reasons, 15 places): guild halls, temples, a treasury, Mournhold. Nearby people were renewed everywhere. `tour-1` had no refusal at all, `crowd-1` 0.1 a frame in the Great Bazaar (that build does not count reasons). Files: `claude/v536/run/out/{crowd-1,tour-1}`.

**What is ready.** `claude/v536/pose/edits.py`: room for 256 meshes a frame, a refusal that can pass no longer counts, a group that was given up gets another try after 1,200 frames, and a line `NEAR_WHY` plus at most 24 lines `NEAR_NOT` with the names of the meshes in `openmw-claude-sweep.txt`. Switch `config/pose-queue-64` = old rules. Units so far: `claude-pose-skin-v536-a`, `claude-pose-sink-v536-a`, `claude-scene-v536-why-b`; link `crowd536a` (test only).

**Next.** `parade` (every outfit, head, hair and race of the three master files once, 391 people) and `creatures` (89 models) look for a mesh that the refresh never accepts.

### 2026-12-22 06:52 CST: opus-work, People in crowds: the console's own counters, a second limit found, the fix written (not built yet)

Class: **physical PS3** logs (read only, five earlier pulls) and code reading. Nothing new ran on a console.

- Compared the refusals of the "redraw a stored person with a new pose" path over all pulls. Windows of 256 frames with 25 to 179
  refusals occur in every session, nearly always together with several newly built people and 32 to 54 refreshed meshes a frame on
  average. Only the 5.28 session (`20261221-210125Z`) ends with nobody nearby on the fast path (35.7 meshes a frame belong to three
  distant people, the five near ones are drawn the ordinary way for the rest of the session).
- What the resource sink itself reported in the same sessions (`CLAUDE_POSE` lines of `openmw-claude-spu.txt`): 5.28 asked 1,151,674,
  could not do 90 (busy 50, missing 7, failed 33); 5.34 (`20261222-033220Z`) asked 579,584, could not do 141 (all busy). So the
  hundreds of refusals cannot come from the sink. They come from the skinning code's own checks, of which only the full queue (64
  meshes a frame) passes again. Every one of them counts towards "twelve refusals: give this group up for good".
- **A second limit, invisible in the emulator:** a refreshed mesh needs a second buffer while the graphics chip still reads the first.
  The pool holds 256 of them (`MaxTwins`). The console reached 256 in two sessions (5.28 and 5.34); in 5.34 the 141 refusals above are
  exactly that. RPCS3's chip is never busy, so runs there never fill the pool (switch `pose-busy-test` imitates it).
- **Fix written, not built:** `claude/v536/pose/edits.py`. Skinning: room for 256 meshes a frame instead of 64, 256 remembered misses
  instead of 32, and each refusal says its reason. Sink: the same sizes, 512 second buffers instead of 256 (still at most 8 MiB of
  video memory), a larger table of remembered places (512 -> 2,048). Scene: a refusal that can pass no longer counts towards giving a
  group up (60 such in a row do), a group that was given up gets another try after 1,200 frames, and the sweep file names the groups
  and meshes concerned (24 a session). Switch `config/pose-queue-64` = the old rules. About 11 KB of static memory.
- Test for it: plan `muster` (14 guards in full armour, about 170 meshes, twice for 40 s) and `run/crowdcmp.py`. The old limit must
  lose people there, the new one must not. Then `pose-queue-test` (limit 12), `pose-busy-test` (the `failed` count must stay 0), and
  timing on one link with and without `pose-queue-64`.
- If it does not prove itself, 5.36 ships from `davit536a` without it. The function runs of the queue wait for that decision
  (`run/queue-davit.txt`, line `until claude/v536/logs/go-functions`).

Also prepared: the display runs `shown-*` (seven profiles) at the end of the queue; the plan `shown` now also shows people close by and
opens the window again after travelling; `mods/edit_crew.py` (landing places for companions without a navigation mesh) is written but
**not applied**: `crew-2` decides whether it is needed.

### 2026-12-22 06:54 CST: opus-work, Inventory window against 5.35 as released (RPCS3, on/off/off/on order): 4.6 times faster at a change of category, 14 MiB more free

Class: **RPCS3**, 720p, both mods, 263 items in the pack, quiet PC, order `browse-a1` (`davit536a`), `browse-o1`, `browse-o2` (`tide535a`
with 5.35's mods and engine scripts), `browse-a2` (`davit536a`). All four: exit 0, DONE after 99 steps. Table: `python -B
claude/v536/run/windowcmp.py browse-a1 browse-a2 browse-o1 browse-o2`.

- Opening until it runs smoothly: 1,756 / 1,836 ms against 2,839 / 3,030; second opening 1,165 / 1,176 against 3,093 / 3,292.
- One change of category (average of 22): 450 / 481 ms against 2,138 / 2,100; longest single frame 379 / 418 against 2,058 / 1,987.
- Rows: 42 / 44 ms a frame against 137 / 129; pages 87 / 89 against 261 / 239; selection in the list 58 / 60 against 142 / 140, in the
  grid 55 / 54 against 194 / 188; tooltip 21 / 23 against 51 / 52. Idle is the same (21 against 21 / 23).
- Script heap at most 9.6 / 9.8 MiB against 14.9 / 15.7. Least kernel free 44.3 / 43.5 MiB against 30.2 / 29.2.
- **Not met in the emulator:** "in use no frame over 50 ms". With 263 items a change of category still has two frames of 100 to 400 ms.
  The console does script work about three times as fast (estimate), so 40 to 140 ms are to be expected there. Next: look at what is
  left in the recording `browse-5r`.

### 2026-12-22 07:02 CST: opus-work, The open window at rest: 0.6 ms more script time than the game's own, and shorter frames (RPCS3)

Class: **RPCS3**, 720p, quiet PC, `davit536a`, 263 items in the pack. `idle-7` (both mods) against `idle-2` (Watercraft only, so the game's
own inventory window opens). Both exit 0, DONE. `python -B claude/v536/run/phases.py idle-7 idle-2`, ms a frame, three openings each:

| | script time on the main thread | whole frame | rendering | drawing the interface |
|---|---|---|---|---|
| the mod's window, nothing touched | 2.44 / 2.43 / 2.35 | 20.3 / 20.0 / 19.6 | 12.5 / 12.1 / 11.9 | 8.9 / 8.4 / 8.2 |
| the game's own window | 1.83 / 1.88 / 1.95 | 24.3 / 24.8 / 25.4 | 18.2 / 18.0 / 18.6 | 13.2 / 13.1 / 13.3 |

- Plan 6.4, "idle window: Lua sync within 1 ms of the stock inventory": **met in the emulator** (+0.5 to +0.6 ms; the 5.31 console session
  had 4.12 against 0.59 ms).
- With all windows closed the inventory mod costs nothing that can be seen: 3.60 / 3.48 ms against 3.68 / 3.77 without it.

### 2026-12-22 07:15 CST: opus-work, Standing still with the mods off and on: 5.36 takes 6.1 MiB for both mods, 5.35 took 9.8 (RPCS3)

Class: **RPCS3**, 720p, Balmora after loading, nothing touched, second half of each run (`python -B claude/v536/run/still.py still-m0
still-m7 still535-m0 still535-m7`). 5.36 = `davit536a`, 5.35 = `tide535a` with its own mod files and engine scripts.

| | kernel free, mean / least (MiB) | heap in use | script time on the main thread | on the script thread |
|---|---|---|---|---|
| 5.36, mods off | 61.35 / 61.07 | 59.60 | 2.66 ms a frame | 3.13 |
| 5.36, both mods | 55.30 / 54.95 | 64.35 | 3.43 | 5.23 |
| 5.35, mods off | 59.36 / 59.13 | 62.18 | 2.79 | 3.27 |
| 5.35, both mods | 49.53 / 49.32 | 69.50 | 3.33 | 5.39 |

- With both mods on 5.36 has 5.8 MiB more free than 5.35, with the mods off 2.0 MiB more.
- Plan 6.4, "within 6 MiB of mods off": 6.05 on average, 6.12 at the least value. **Missed by a hair** at rest.
- "Mods' share of Lua sync under 0.3 ms with windows closed": +0.77 ms here (5.35 +0.54). By the estimate that a console does this work
  three times as fast about 0.26 ms; the 5.31 to 5.34 console sessions showed 0.3 to 0.5 ms. Between two runs this figure moves by
  about 0.2 ms, so 5.36 and 5.35 do not differ in it.

### 2026-12-22 07:33 CST: opus-work, Crowd fix linked, creatures with many pieces, list edits, companion run

**Crowd fix built and linked** (switch `config/pose-queue-64` = 5.35's rules). Units: `claude-pose-skin-v536-b` (member 57, `ac9f5b88…`),
`claude-pose-sink-v536-b` (438, `12a4d56d…`), scene `claude-scene-v536-b` (`bb502027…`) and `-c` (`58a094fc…`). Each builder made 5.35's object
first. Links, both checked against 5.35's record plus exactly my units: `crowd536b` (ELF `a940a66a2b02ed8d`, EBOOT `80811c08939e30e8`) and
`crowd536c` (ELF `6ecb608cbe848e54`, EBOOT `25d2d61726183086`, 16,800,544 bytes, script `links/run_crowd3.sh`, log `logs/link-crowd536c.log`).
- **Kinds of memory loads** (host, disassembly, function by function): the new objects of 57 and 438 hold exactly the same number of `lwa`, `lvx`,
  `lvewx`, `stvx`, `lwarx`, `ldarx` in the same functions as 5.35's; no `lha`, `lvlx`, `lvrx` at all. So the console's rule about loads from
  video memory is not touched.
- **New finding, creatures** (RPCS3, `creatures-1`, link `crowd536a`, all 89 creature models close by): 9 models have more than 16 skinned pieces
  (pack guar, clannfear, scamp, kwama worker, warrior and queen, dremora, lich, one without a name). The scene gives up the cheap redraw above
  16 pieces, although the renderer stores groups of up to 48. Up close such a creature costs its 17 or more pieces the ordinary way in every
  frame. On the console one piece costs 64-240 us that way against 14-20 us for a refresh (5.28/5.34 logs), so roughly 1 to 4 ms a frame for each such creature
  (estimate). `claude-scene-v536-c` raises the limit to 48 under the same switch.
- Guars lose the redraw in the emulator because the main processor's writer refuses one of their meshes (`failed=12`). On the console the SPU
  writes these meshes and none of eight sessions shows a failure there (`spu_failed=0`, `writer_failed=0`); no change.
- `parade-1` ended at step 6: people of the line-up killed the test player. The line-ups now switch the AI off and make the player invulnerable.

**Inventory scripts, sixth version** (host proof only so far): after a change of category every visible row was built and then updated a second time
one frame later, and the header was updated although the same columns stayed hidden. Both are left out now (`uitoolkit/components/item_list.lua`,
`column_sorter.lua`, applied with `mods/edit_inventory.py`; 30 files now differ from 5.35's payload). New host test `mods/host/list_test.lua`: 5.35's
whole item table beside 5.36's under random use, 10 series, about 16,000 frames: the same widgets after every frame and the same drawing order;
6 of 6 broken versions noticed; widget work down by 25 to 31 %. Log `logs/list-test.log`. The emulator timing comes with the next `browse` run.

**Companion run `crew-2`** (RPCS3, `davit536a`, 17 pictures in `run/out/crew-2/shots`): guard aboard, rowing and in all three views, chest hidden and
back, lantern on and off, menu parts, towing (1,050 units), drifting, travel away and back while it drifts, save and load ashore all work. It
ended at step 93 because my test tried to board from the dock while the boat had drifted 3,400 units away (test corrected).
Open question: 18 s after the player had gone to the dock the guard still stood in the boat, and no `CREW_LEAVE` line came. The `CREW_ASHORE` lines of
earlier runs came from towing or from the test moving on, not from the guard walking off. New plan `ashore` prints what the boat's scripts hear.

### 2026-12-22 08:03 CST: opus-work, Crowd fix proven in the emulator, companion question settled

**Crowd fix proven in the emulator** (RPCS3, one link `crowd536c`, plan `muster`, 14 guards in full armour close by, order new-old-old-new,
quiet PC; runs `muster-n1/o1/o2/n2`, read with `run/crowdcmp.py` and `pose/near.py`):

| | new rules | `pose-queue-64` |
| --- | --- | --- |
| whole frame, ms (two crowds in each run) | 81.9 81.0 / 83.7 84.0 | 109.5 108.8 / 104.3 105.1 |
| rendering, ms | 58.8 57.6 / 60.2 59.4 | 90.8 88.0 / 82.2 83.3 |
| ordinary drawings per sampled frame | 4.1 to 4.9 | 25.3 to 26.8 |
| refused because the queue was full, groups given up for good | 0, 0 | 896 and 791, 68 and 62 |
| the hall without guards, ms | 21.2 to 22.6 | 21.3 to 23.1 |

- With 5.35's rules 35 groups are given up within seconds of the crowd's arrival and never come back; that is the mechanism behind the slow
  stretches of the console sessions. Not measured on a console.
- Console path of three times as many refreshes, checked by reading: skin jobs wait and start over when their 64 KiB of bone matrices are full
  (`claude_skin`, `arena_drains`), the SPU ring of 16 waits when full, second buffers stay within 8 MiB. Nothing is dropped.

**Companion and going ashore: no fault** (RPCS3, `crowd536c`, `ashore-1/2/3`, pictures in `run/out/ashore-*/shots`). The guard leaves the boat within
1 s of the player standing on flat ground or swimming (`CREW_LEAVE`), climbs out by himself, follows, and boards again later. In `crew-2` and the
first two spots here he stayed because the player stood on the rounded rim of the Telvanni dock: the mod looks straight down for a flat surface
(normal 0.42 at one spot, nothing within 40 units at the other). The mod's rule, the same in 5.35, not changed. `mods/edit_crew.py` stays an
unused trial. Plan `crew` now goes ashore at a flat spot; `crew-3` is queued.

**Package dry run with `crowd536c`**: 5.35's payload plus exactly the 30 edited mod files (`logs/package-dry-crowd536c.log`).
**Window batches**: with 263 items no batch was ever pushed out of the 640 entries (`geometry_evicted=0` in all windows of `browse-a1/a2`, `uses-536c`).

### 2026-12-22 08:21 CST: opus-work, All people and creatures through the new rules; load kinds of all objects

**People and creatures line-ups on `crowd536c`** (RPCS3):
- `parade-3`: all 391 people of `outfits.json`, 36 steps, DONE; no group lost the redraw from storage (`NEAR_NOT` never appears). `parade-2` stood still at step 20,
  because one of the 12 people opened a conversation by force; I stopped it, the test now closes such windows (`CLOSED Dialogue` once in `parade-3`).
- `creatures-2`: all 89 creature models; one group stays on the ordinary way (`why=many`, more than 48 pieces), before nine did. `big-n1` names it: the hunger.
- `big-n1` against `big-o1` (`pose-queue-64`), eight pictures each of twelve large creatures: the same but for the moment of the idle animation. Groups renewed per
  frame of about 2.9 near: 2.3 to 2.9 against 0 to 1.0; cull time 5.1 to 6.5 against 8.2 to 9.9 ms.
- Old gap found on the way, not touched: two untextured pieces in the line-up are refused by the renderer (`REFUSED_DRAW n=17 stage=bridge code=12200` among people 144 to
  155, `n=19 stage=program code=8 sha=75de4498f9751e5a` among 180 to 191). All other `refused_draw` lines are notices of the fallback path, which draws the piece.

**Loads that would hang on a console's video memory**: every object of the candidate compared with the object it replaces, function by function
(`build/load_kinds_all.sh`, logs `load-kinds-all.log`, `load-kinds-2.log`; member 359 was compared by hand earlier). Sink, skin, scene, window bridge and window
manager have the same kinds in the same functions, but for atomic counters. New `lwa`/`lha` stand only in new functions that read main memory (hull check, oars, shared
script code, vector names, window properties).

### 2026-12-22 08:30 CST: opus-work, Crowd fix under stress; crowd536c chosen; timing runs released

**Two stress runs of the crowd fix on `crowd536c`** (RPCS3, 14 armoured guards close by, both DONE, 0 problems):
- `muster-b1` with `pose-busy-test` (imitates a graphics chip that still reads the meshes, as the console's does): six report lines, about 194,000 refreshes asked,
  `failed=0`, `refused=0`, `fresh`/`swapped` 99,620 and 2,308. Second buffers in use: up to 273 (1.87 MB). 5.35's limit is 256, so 5.35 cannot serve this crowd on a console;
  5.36's limit is 512 at the same 8 MiB cap. Nobody was given up, no refusal in any window.
- `muster-t1` with `pose-queue-test` (room for 12 meshes instead of 256, to force refusals): 2,409 refusals because the queue was full, 36 of 46 groups given up after 60
  refusals in a row, the others kept their storage. The second attempt after 1,200 frames is not shown yet: the crowd stood for only about 900 frames. `muster-t2` (plan
  `musterlong`, 200 s per crowd) is in the queue for that.
- **Decision: `crowd536c` is the link of the 5.36 package** unless a later run speaks against it. Fallback without the crowd fix: `davit536a`.

Timing runs released at 08:29 (`go-late`): `scrape-p1` (profile), `first-n1/o1`, `board-o1/n1`, `browse-s1/s2`.

### 2026-12-22 08:40 CST: opus-work, Contact sounds explained (scrape-p1)

`scrape-p1` (`crowd536c`, both mods, sampler on, RPCS3): eight rounds along a beach and rocks, 135 steps, DONE, 0 problems.

- **The single slow contact sounds are file loads, not a fault.** Of the boat's sound updates only the ones that start a sound are slow: 6 to 31 ms, at most two or
  three a round, also in later rounds. The port keeps 1 MiB of decoded sounds (`buffer cache min/max = 1` in the settings), the boat's six contact sounds alone are
  1.07 MiB and are played in turn, so the next one has often been dropped: 15 loads in 380 s. A load is spent on opening the file, reading it and the copy
  (`OpenALOutput::loadSound`, 162 samples). It runs on the script thread, which has 15 to 20 ms to spare beside a console's rendering by estimate, so it should cost no
  frame there. A larger cache would cost main memory in all play; not changed. 5.35 did the same loads through FFmpeg.
- Motion per frame, mean / 95 % / longest: beach 5.9-10.3 / 11-31 / 36-98 ms, rocks 4.3-5.1 / 9-12 / 19-58, turning against the rock 3.9-6.5 / 6-15 / 8-37, backing out
  3.3-4.1 / 5-7 / 7-19. (With the sampler, which slows the emulator.) The heavy rounds are those that slide along the beach in 50 to 70 frames.
- Script heap at the ends of the rounds: 6.8 to 9.4 MiB, no growth (first round 8.1/8.0/7.6/8.1, last 9.1/8.6/8.0/6.8). `scrape-1` measures it without the sampler.

### 2026-12-22 08:51 CST: opus-work, Boarding against 5.35 as released

RPCS3, 720p, both mods, quiet PC, all DONE, 0 problems. 5.36 = `crowd536c`, 5.35 = `tide535a` with the 5.35 mods.

| run | what | kernel free before / least / end (MiB) | longest frame of boarding, of the views, of leaving (ms) |
|---|---|---|---|
| `board-n1` | 5.36, five boardings | 51.6 / 50.1 / 53.0 | 162 149 161 164 132; 161 154 134 150 159; 127 106 129 192 165 |
| `board-o1` | 5.35, five boardings | 46.2 / 17.7 / 17.7 | 816 788 804 841 727; 843 857 717 727 815; 595 541 511 541 521 |
| `first-n1` | 5.36, two boardings, rowing between | 50.5 / 50.3 / 51.8 | 170 190; 179 197; 187 151 |
| `first-o1` | 5.35, two boardings, rowing between | 45.2 / 36.1 / 36.1 | 817 828; 813 828; 615 602 |

- 5.35 loses 5.7 MiB a boarding here (console 5.34: 4.1 to 4.6), 5.36 nothing. Plan 5.7 is met but for "no frame over 50 ms", which this emulator cannot show: a frame
  on foot at that place already takes 60 to 90 ms.
- On foot at the dock single runs differ widely in both versions (59 to 106 ms), nearly all of it in the physics column (8 to 47 ms): not to be read from one pair.
  `stand-n1/o1/o2/n2` (plan `stand`, 75 s) are queued behind `browse-s2` for a direct comparison. Balmora standing still was equal (54.1 against 53.8 ms).
- New plans: `stand`; `loads` (20 times save and load, seated in the boat) and `walks` (ten rounds through eight halls full of containers) for plan 7.4, queued as
  `loads-1` and `walks-1` before the display runs; `musterlong` as `muster-t2`.

### 2026-12-22 09:00 CST: opus-work, Sixth version of the inventory scripts measured

RPCS3, 720p, both mods, 263 items, quiet PC: `browse-s1`, `browse-s2` (`crowd536c`, sixth script version) beside `browse-a1/a2` (fifth) and `browse-o1/o2` (5.35 as
released). All DONE, 99 steps. Tools: `run/windowcmp.py`, new `run/opening.py` (opening and change of category from the raw frame lists).

- One change of category 353 / 354 ms (fifth version 452 / 481, 5.35 2,138 / 2,100); longest frame 338 / 334 (379 / 418; 2,058 / 1,987).
- Opening 1,735 / 1,697 ms, again 1,140 / 1,026 (5.35: 2,839 / 3,030 and 3,093 / 3,292). Everything else as with the fifth version.
- Least kernel free 45.0 / 45.0 MiB (5.35: 30.2 / 29.2). Script heap at most 9.7 / 10.1 MiB (14.9 / 15.7).
- The table in `release/texts/Tests.md` now holds these two runs.

### 2026-12-22 09:11 CST: opus-work, On foot at the dock: 5.36 is not slower

RPCS3, 720p, both mods, quiet PC, order new, old, old, new: `stand-n1`, `stand-n2` (`crowd536c`), `stand-o1`, `stand-o2` (`tide535a`, 5.35 mods), 75 s of standing at
the Sadrith Mora dock.

- Whole frame 65.8 and 60.8 ms (5.36) against 66.6 and 77.7 ms (5.35): **5.36 is not slower on foot at the dock.** The slow `first-n1` was noise. Script time on the main
  thread 4.12 / 3.87 against 4.63 / 4.72 ms, on the script thread 8.7 / 8.5 against 8.3 / 9.6, rendering 21.3 / 21.4 against 20.0 / 20.9; physics jumps between 13 and 23
  in both.
- Script heap at the end 6.6 / 6.5 against 8.9 / 8.8 MiB.
- At 09:06 I created `logs/go-functions`: the rest of the queue (function, memory and display runs, about two and a half hours) now follows without a stop.

### 2026-12-22 09:41 CST: opus-work, All seven boats: DONE; harness faults of the split-screen trial; creatures-2's load failure; 5.37 groundwork

RPCS3, 720p, both mods, `crowd536c`, real virtual gamepad.

- **`fleet-2`: DONE, 244 steps, 0 problems, 0 doubts.** Every one of the seven boats was boarded, rowed ahead, turned, backed up in all three views and left; each built
  its hull plan (`[PS3HullSweep] active=true`). 21 pictures looked at (`run/out/fleet-2/sheet.jpg`): all right. Kernel free 50.70 first / 43.01 least / 50.70 last MiB.

  | boat | movement ms mean / 95 % / longest |
  |---|---|
  | gondola | 5.60 / 10.90 / 76.48 |
  | canoe | 9.62 / 27.05 / 41.78 |
  | Dunmer rowboat | 7.46 / 15.63 / 52.12 |
  | Imperial rowboat | 7.94 / 21.65 / 54.42 |
  | Imperial skiff | 13.88 / 56.90 / 121.91 |
  | two-seat test boat | 7.30 / 16.25 / 27.69 |
  | Dunmer ship | 7.24 / 25.27 / 44.17 |

  The Imperial skiff's figure comes from my test: four other boats lay around it (up to 222 triangles near the hull, about 12 ms of engine work a move). No change.
- **`helm-3`: DONE, 77 steps, 0 problems.** As `helm-536`: all three views turn fully both ways, the pitch limits are reached, R3 changes and recentres, looking never turned
  the hull, cruise on and off, inventory and main menu at the helm, save and load aboard in first person (view and seat come back), standing up and boarding again. Kernel
  free 50.26 / 43.51 / 45.82 MiB. After the load the boat moved only 2 units: its bow lies against the shore where the cruise ended (`SLIDE`, terrain ahead).
- **`split-1`, `split-2`: failures of my own harness, not of the game.** `split-1`: the launcher read the last run's `DONE` in the old log and closed the emulator after
  6 s (fixed in `run/go.py`: only a log written after the start counts). `split-2`: my presses opened Mod Config but never went down to SplitscreenMP (entry 23), so Cross
  switched "AURA Weather Sounds" off for the next start, and the plan then waited in the paused main menu; I ended it. The game wrote
  `userdata/openmw/baked-mods.cfg.0` for that switch; it is now in `run/out/split-2/`, no other run started with it. `go.py` now moves whatever a run leaves in the game's
  user folder into the run's own folder, and writes an end line for a run that has none. `split-3` (22 presses down) is queued after `uses-3`.
- **`creatures-2` had one load failure that I had not reported:** `Failed to load 'meshes/r/xhircinewolf.nif': std::bad_alloc`. 89 kinds in 75 s and nothing dropped for
  60 s: kernel free fell from 62.95 to 2.26 MiB. The request was 32,791 bytes, so it is not a large block of my reader. `creatures-3` (kinds 78 to 88 alone) is queued.
- "Object is not available": 0 lines in all 48 runs counted, 5.35 and 5.36, except `browse-v1` (before the fix).
- Queue order changed at 09:35: the seven display runs come before the long loops, so that a visible fault shows early.

Groundwork for 5.37 (host, read-only; tools in `claude/v536/next/`):

- **Shared type functions:** the script engine holds 26,528 C functions (1,751 KiB) because sol makes the same closure for each of five tables per type. Sharing them would
  save about 1.36 MiB in every game.
- **Compact file list:** `VFS::Manager` keeps 21,504 paths in a `std::map`, about 2.5 MiB. A sorted list with shared beginnings needs a fifth of that. `vfs/manager.cpp`
  (member 28) was rebuilt byte for byte with its plain flags. First version in `claude/v537/files/`, host test under way. Nothing of it goes into 5.36.

### 2026-12-22 09:50 CST: opus-work, Inventory functions: DONE; split screen still not reached; a test of mine took the PC's memory

- **`uses-3`** (RPCS3, 720p, `crowd536c`, mask 7, virtual gamepad): DONE, 106 steps, 0 problems. All 67 state lines equal `uses-536c`, which had been compared with 5.35;
  28 pictures (`run/out/uses-3/sheet.jpg`) equal but for the sea behind the window. `FOCUS Container >InventoryExtender:Container`,
  `FOCUS Barter >InventoryExtender:Inventory`. Kernel free 50.63 first / 47.63 least / 48.57 last MiB (5.35: 45.01 / 29.01 / 33.51).
- **`split-3`**: the page of SplitscreenMP was not reached. Settings pages of some mods take seconds to build and swallow presses, so 22 presses moved 11 entries; Cross
  then switched the Optimization Patch off for the next start (`run/out/split-3/left/baked-mods.cfg.0`, taken out of the game's folder by `go.py`). Useful side result: 720p
  over-under, both views, menus and the Council Club run without a problem. `split-4` with longer pauses is queued after `crew-3`.
- **The Linux machine was ended by Windows at 09:43, 09:45 and 09:47** ("low virtual memory"). Cause: my host test for the 5.37 file list listed a range without an end
  (a prefix ending in byte 0xFF, undefined in the original code; no file name of the game has it). Not a shortage of the PC: 14.8 GB of commit are free during a run. The
  test now has a memory limit. No emulator run was disturbed (`uses-3`, `split-3` DONE).

### 2026-12-22 09:59 CST: opus-work, Companion and boat fittings: DONE; two memory units for 5.37 written and tested on the host

- **`crew-3`** (RPCS3, 720p, `crowd536c`, virtual gamepad): DONE, 103 steps, 0 problems, 18 pictures looked at (`run/out/crew-3/sheet.jpg`). Companion boards, sits, rows
  in all views, stands up, gets out once the player stands on the shore, boards again; chest hides and comes back; boat menu, lantern on and off, towing; boarded while the
  boat drifts, left while moving; Balmora and back with the boat adrift; save and load ashore, then rowing again. Kernel free 50.95 first / 40.51 least / 41.20 last MiB
  (arena 78 to 87 MiB after the travels).
- **`split-4`**: still not at the SplitscreenMP page (19 of 22 presses arrived; pages with settings are slow to build). DONE otherwise, 0 problems. `split-5` with longer
  pauses follows after the display runs. If it fails too, split screen stays under "Not tested".
- **5.37 unit "compact file list"** (`claude/v537/files/`, component 28 `vfs/manager.cpp`): sorted paths without their shared beginnings, 32-bit pointers, about 0.4 instead of
  2.5 MiB. Host test with the real 33,460 names and 200 random lists: 6.3 million answers equal to the original, also under the sanitizer. Switch `file-map-original`.
- **5.37 idea "shared type functions"** (`claude/v537/lua/SharedFunctions.hpp`, wrap of `lua_pushcclosure`): 6.3 million random calls right in two script engines that come
  and go, with the script engine's own checks on; in the engine's own vector bindings 408 of 585 function objects disappear and 66,927 lines of what scripts see stay equal.
  For the whole game that is about 1.2 MiB by estimate.
- Nothing of these goes into 5.36.

### 2026-12-22 10:07 CST: opus-work, Display runs: a mistake in my test plan; file list for 5.37 proven on the host

- `shown-ou720` (RPCS3, 720p over-under) hung with the inventory open: my plan named two buttons (`RT`, `LT`) that the virtual pad does not know, so the pad helper ended and
  nobody closed the window. Not a fault of the game: it went on drawing (frame 7,628). Plan corrected and every button name of every plan checked; the run is repeated as
  `shown-ou720b` after the other display runs. Its first eight pictures are right in both eyes.
- Looked at on the way: after a change of category the tooltip of the item before stays until the selection moves. 5.35 does the same (`uses-535/03-category1.jpg`).
- Compact file list (5.37), host: 6,274,660 answers equal in 200 lists, 898,660 under the sanitizer, 13 of 13 broken versions noticed (`claude/v537/files/mutants.log`).

### 2026-12-22 10:25 CST: opus-work, The late-frame log is wrong on the console; the final 5.36 link gets a corrected one (count536a)

- **Finding (physical PS3 logs, 5.28 and 5.19 pulls):** the thread that writes `openmw-claude-slowframes.txt` starts a frame when it sees the phase `frame_begin`, looking every
  2 ms. On the console that phase is over within a fraction of that, so 98 of 100 frames are missed (1,450 found of 78,590). Every `SLOW_FRAME` and `LATE_PHASES` line of a
  console session sums up dozens of frames. Plan item F-6 ("sweep 19 ms per late frame") rests on that; corrected in plan section 13. Not affected: `worst_frame_us` in the
  performance table, the mods' own `SLOW_FRAME` lines, and with them every number in the 5.36 test notes.
- **Where the 5.28 session (58 min, frame packing, no mods) loses time:** 82 % of the frames are on the 24 Hz cap, 14 % take 45 ms or more, 2.2 % 64 ms or more. Rows with 20 to
  50 % late frames spend 12.0 ms a frame on drawing unstored pieces, rows without late frames 2.0 ms. In the windows with the most of it 3.6 people a frame were on the slow way,
  otherwise 0.5 to 1. That is what the crowd fix in 5.36 removes. The other large part are single long frames (4 % of the frames in the middle group); their cause needs the
  corrected log.
- **Change for 5.36:** `claude-scene-v537-a` (scene, from `claude/v537/scene/build233.py`) is `claude-scene-v536-c` with one condition changed in that thread: a frame starts with
  the first phase after drawing. New link **`count536a`** (`links/run_count.sh`) = `crowd536c` with this object. All runs from `shown-720p` on use it. The runs before stand for
  the same code apart from that thread. Reason for doing it now: the owner's next long session then shows what late frames are made of.
- Display runs so far, all DONE with 0 problems and pictures right in both eyes: `shown-sbs720` (1,025 copied draws checked, 0 wrong), `shown-packed` (878, 0),
  `shown-1080p` (818, 0), `shown-ou` (593, 0). View pictures in `evidence/camera/`.

### 2026-12-22 10:39 CST: opus-work, Every display setting: seven runs, all right

Class RPCS3, plan `shown` (34 steps, virtual gamepad, both mods). Folders `run/out/shown-*`, contact sheets `sheet.jpg`, view pictures in `evidence/camera/`.

| Setting | Run | Build | Problems | Pictures | Left-eye copies checked / wrong |
|---|---|---|---|---|---|
| 1080p | `shown-1080p` | crowd536c | 0 | 13 | 818 / 0 |
| 1080p over-under | `shown-ou` | crowd536c | 0 | 13 | 593 / 0 |
| 1080p side by side | `shown-sbs` | crowd536c | 0 | 13 | 575 / 0 |
| 720p | `shown-720p` | count536a | 0 | 13 | 874 / 0 |
| 720p over-under | `shown-ou720b` | count536a | 0 | 13 | 697 / 0 |
| 720p side by side | `shown-sbs720` | crowd536c | 0 | 12 | 1,025 / 0 |
| 720p frame packing | `shown-packed` | crowd536c | 0 | 12 (one eye only) | 878 / 0 |

- `shown-ou720` was stopped by me: my plan named two buttons wrongly, the pad helper ended and the game waited. Repeated as `shown-ou720b`.
- **`count536a`** (package link) verified: ELF `c22851dd3f4594b1`, EBOOT `7ae83cc41aaa946d`, 16,800,176 bytes. Its record differs from `crowd536c` only in the scene object and what follows from it. The two
  scene objects have the same kinds of memory access (`build/load_kinds.py`). The corrected log counts frames in the emulator: 413 in the first 60 s window of `shown-720p`.
- Split screen: `split-5` runs now as the last try. `split-4` ended without a fault but did not reach the page (my button pauses were too short for the emulator).

### 2026-12-22 10:47 CST: opus-work, Correction: sharing the type functions saves 0.3 MiB, not 1.2

- **5.37 idea "shared type functions", counted in the heap of a real run** (`run/prof/heap-b-m0.heap`, build with 5.36's lazy vector fields): 9,064 function objects are alive
  (666 KiB), 6,463 of them copies (470 KiB). My unit `claude-functions-v537-a` shares four of five, so it would save about 0.3 MiB. The 1.2 to 1.36 MiB that I wrote at 09:35 and
  09:59 hold only for the heap before the vector-field unit (22,359 objects, 1,134 KiB in copies). That unit, which is in 5.36, already took most of it.
- Order for 5.37 by proven size: compact file list 2.2 MiB (estimate from the host test with the game's own names), descriptor table 1.25 (measured by Codex), window packet queue
  1.0 (measured by Codex, needs a test with a large menu), then this one.
- Plan 7.3 checked against the current map (`next/mapsize.py`): the serializers and sqlite are already out since 5.04. Recast and Detour are 0.17 MiB, not 0.53. The 0.94 MiB
  named "RecordDependencyQueue" are the joined text constants of the whole program, which the map books under one file. They cannot be taken out.

### 2026-12-22 11:02 CST: opus-work, Split screen works in 5.36 (RPCS3): joined, played, saved, left

Class: RPCS3, 720p 3D over-under, both mods, two virtual gamepads, link `count536a`. Steered live with `run/live.py`.

- `split-7`: Mod Config > SplitscreenMP, "New from Player 1", "Start SplitscreenMP". Both players walk and turn outdoors, stand in the Council Club with people, player 2's own menu (inventory, spells) and player 1's window work. DONE 28 steps, 0 problems, left-eye copies 1,788 compared / 0 different, kernel free least 50.70 MiB.
- `split-8`: joined, both walked, "Save both and leave". The whole picture and the full view range (5165) came back. DONE, 0 problems, 2,002 / 0, kernel free least 49.95 MiB.
- Outdoors the view ends at 1,024 units while two play (`exterior_video_settings ... d=1024`). That limit comes from `splitscreen-range-526-a`, whose receipt is in 5.35's own link; `splitscreen/README.md` line 17 still says 2,048. Switch file `split-range-original` gives 2,048 back. Named in the 5.36 README.
- The saves that joining and leaving write (`Split_template`, `SplitscreenMP_return`, `Player_2/SplitscreenMP`) were moved to `run/out/split-7/left` and `run/out/split-8/left`. The emulator's own six saves have the hashes of before.
- `sides-3`: like `sides-1` and `sides-2`, the chest's side at a chest, the player's side at a merchant, twice each. Three game starts, all the same.
- Package trial with `count536a`: passed, exactly the 30 edited mod files differ from 5.35 (`logs/package-dry-count536a.log`).

Not tested: split screen in frame packing, or with the players far apart.

### 2026-12-22 11:16 CST: opus-work, Creatures and second attempt: done; the console's SPU path was never in my emulator runs, now tested; queue reordered

Class: RPCS3, link `count536a`.

- `creatures-3` (the last eleven kinds alone): DONE, 0 problems, all loaded, nobody on the slow way. The load failure of `creatures-2` came from 89 kinds in 75 s.
- `muster-t2` (`pose-queue-test`, room for 12 meshes): DONE, 0 problems. 36 groups given up at frame ~1,000, all 36 tried again after 1,200 frames (`retried=36`), 27 given up again because the test limit still holds, the others stay on the quick way. The same in the second crowd. The retry works.
- **Gap found:** the console log of 5.34 says `stage=modes skin=1 replay=3 async=1 pack=1`: the owner's console has the switch files `spu-skin`, `spu-replay`, `spu-async`, `spu-pack` from v4.86 (FTP). No package holds them, so no emulator run of 5.36 took that path, and the crowd fix sends up to four times as many meshes through it. Three runs added: `spu-check-1` (`spu-pack-check`: every refreshed mesh written both ways and compared), `spu-fast-1` (console's switches, 720p over-under, pictures), `spu-busy-1` (the same with `pose-busy-test`).
- `scrape-1` dropped: `scrape-p1` did the same eight rounds (script heap 6.8 to 9.4 MiB, kernel free 50.0 to 52.7 MiB, no trend), `verify-1` does them again with every ray checked.
- New measuring link `count536p` (count536a + `alloc/prof-a`, never for a package), run `browse-p1` queued: plan 6.4 "no single allocation over 64 KiB when a 240-item inventory opens" had no evidence.
- For 5.37: the Lua registry holds 20,048 slots in use of 32,768 (512 KiB, `next/luarefs.py`), mostly references of script-made widgets; under 16,384 it would halve. The heap picture was taken with OpenMW's stock settings script, so count again with the released one first.
- For 5.37: descriptor table adapted from Codex's 5.28 lab to any link (`claude/v537/opd/`: `compact.py`, `hook.py`, `link_opd.py`). Audit of `count536a`: 54,265 of 108,223 entries needed, 1,294,992 bytes can go. Trial link `opd537a` running.

### 2026-12-22 11:21 CST: opus-work, The console's SPU path under the crowd fix: 130,665 compared, none different; compact descriptor table linked and proven (5.37)

Class: RPCS3 for the runs, host for the link proof.

- `spu-check-1` (`count536a`, switches `spu-skin spu-replay spu-async spu-pack-check`, 14 armoured guards twice, then six creatures): DONE, 0 problems. 130,665 refreshed meshes written by the SPU and by the main processor and compared: 0 different. 129,971 skinning jobs, 0 failed, 0 refused, the 64 KiB for bone matrices never ran out (`arena_drains=0`). Pictures right.
- `spu-fast-1` (console's switches, 720p over-under): running, pictures of the first crowd right in both eyes, `spu_failed=0`, right-eye copies 105 compared / 0 different.
- **5.37, compact function descriptor table:** `claude/v537/opd/run_opd.sh` -> link `opd537b`, the same units as `count536a`. 1,310,720 bytes less in the writable segment (4,940,868 -> 3,661,656). Proof in `link_opd.py`: 136,616 stored addresses and all 782,937 calls reach the same functions, thread data, entry point and other segments unchanged, unwind data equal but for the moved personality pointer. The first try stopped on three numbers of a libstdc++ table that look like addresses (named in `compact.py` now); its folder `...-opd537a` is an unfinished link, never use it. Not run yet.

### 2026-12-22 11:26 CST: opus-work, All three runs on the console's SPU path clean

Class: RPCS3, link `count536a`, plan `musterpics` (14 armoured guards twice, six creatures), `python -B claude/v536/run/spusum.py NAME`.

| Run | Switches | Mesh jobs | Failed | Compared / different | Second buffers | Right-eye copies | Left-eye copies |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `spu-check-1` | skin, replay, async, pack-check | 130,677 | 0 | 130,665 / 0 | 0 | none (2D) | 1,932 / 0 |
| `spu-fast-1` | skin, replay, async, pack (720p OU) | 168,477 | 0 | | 0 | 1,869 / 0 | 3,255 / 0 |
| `spu-busy-1` | the same + `pose-busy-test` | 88,474 | 0 | | 5,498 | 2,544 / 0 | 2,525 / 0 |

Pictures of both eyes right in all three. The ring was full 65,000 to 94,000 times a run (the main processor waits a moment, as designed), the matrix store never. The emulator does not show the speed or the video memory rules of a console.

- 5.37: Codex's compact window-packet queue fits the shipped renderer text unchanged (`claude/v537/queue/fit.py`: 17,795 -> 18,049 lines, every edit matches once, both field audits pass). Still to do: review what was added to the renderer after 5.26, build, large-menu test.
- New reader for the memory loops: `claude/v536/run/loops.py NAME` (round by round, with the trend).

### 2026-12-22 11:30 CST: opus-work, Inventory opened and closed a hundred times: flat

Class: RPCS3, link `count536a`, both mods, 263 items, run `cycles-1` (`python -B claude/v536/run/loops.py cycles-1`): DONE 227 steps, 0 problems.

- Kernel free after 10 / 50 / 100 openings: 42.07 / 44.70 / 46.26 MiB, 48.13 eight seconds after the last one. Script heap between 9.2 and 13.4 MiB at the marks (depends on the collector), 7.34 at the end.
- Host, 5.37: compact window-packet queue on the shipped renderer text passes Codex's own test, plain and with the sanitizer (`claude/v537/queue/test.py`). The renderer changed by ten lines since his 5.26 text, all about geometry uploads. Unit `splitscreen-backend-537-queue-a` is building. `claude/v537/links/link537.py` can put it in the place of `splitscreen-backend-526-bridge535a`.

### 2026-12-22 11:34 CST: opus-work, Fifty boardings: flat

Class: RPCS3, link `count536a`, both mods, 720p, run `boats-1`: DONE 275 steps, 0 problems. Every fifth boarding goes through all three views.

- Kernel free: 50.51 MiB before the first boarding, least 48.95, 52.26 at the end. Script heap 6.77 before, 7.0 to 7.8 at the marks, 6.86 at the end. Plan 5.7 "50 cycles flat" met in the emulator.
- `finish536.py` now also takes `claude/v537/scene/*.py` into the source archive: the package's scene object is built there.

### 2026-12-22 11:41 CST: opus-work, 5.37 memory items linked together; soak with both mods prepared; package build started

- **Package build** of 5.36 from `count536a` started 11:35:50 (`logs/package-count536a.log`), while the last four confirming runs go on (loads-1, walks-1, browse-p1, verify-1, verify-2). A real fault in one of them means: move `outputs/OpenMW-5.36` away and build again.
- **Compact window-packet queue** (host + link, class: host fixture): unit `splitscreen-backend-537-queue-a`, object `bacff5d9d55028106e95da552ba4f886f9dfb7f9c0c1c95944a4fe38e3840781`, takes the place of `splitscreen-backend-526-bridge535a`. Codex's own host test passes on the shipped renderer text, plain and with sanitizers; load kinds clean. Links only, never run.
- **Links for the 5.37 trial**, never run in the emulator: `lean537a` (file list, shared type functions, packet queue; EBOOT `6c5e79da…`) and `lean537b` (the same with the compact descriptor table; ELF `4b89ac200cc5135c…`, EBOOT `e112acd25a30b2c9…`; proof 1,310,720 bytes, 54,268 of 108,234 entries kept). Run list ready: `run/queue-lean.txt`, only after the hand-over and the soak.
- **Soak with both mods**: `run/soak.py NAME --link LINK [--loops 40] [--hours 2.2]`, 1,806 steps, about 1.7 hours of play; every loop boards, rows, scrapes the shoal, shows all views, visits three towns and two halls, opens the inventory, saves, loads and reports at the same dock. `loops.py NAME` reads the memory at the dock loop by loop. Not started: the package goes to the owner first.
- **Console phase times read again** (physical PS3, old sampler): in the sampled time of the 5.28 session without mods `Rendering` holds 72.8 %, input 5.3, Update 4.7, mechanics 2.8, lua_sync 2.5; in the 5.34 session with both mods 72.4 %, input 5.6, Update 5.6, world_scene_sweep 4.9. The old sampler missed most late frames, so this is a direction, not a measurement of the late ones.
- Codex's `emit` experiment (one check for four light rows) looked at and left alone: fewer than 400 avoided checks a frame by its own count.

### 2026-12-22 11:49 CST: opus-work, 5.36 package built; twenty saves and loads flat; ray check moved to the front

- **Package** (class: build): `python3 -B claude/v536/release/package536.py count536a claude/v536/links/run_count.sh` ended with rc 0 at 11:42. 777,327,424 bytes, sha256 `83244c7a09aa575ba631a8b460cc9dbc23a0d09d3ccd72bd10e519c2ba5fd806`; 1,216 files, 33 differ from 5.35 (PARAM.SFO, EBOOT, eh-tables, 30 mod files), PIC1 `accddfd6…`. Checked again on its own: hash of the file, 27 mod files equal to the tested ones, the other three are the two READY stamps and the manifest that `make.py` writes.
- **`loads-1`** (RPCS3, 720p, both mods, `count536a`): saved and loaded twenty times at the helm. DONE 108 steps, 0 problems. Kernel free at the marks 47.6 to 48.8 MiB from round 1 to 20 (trend -0.04 a round over the second half), used +0.002, script heap 6.8 to 8.2. Least 45.07, last 46.63 after leaving the boat. The two logged draws are the known harmless ones (c=98 a=6, tx_sail.dds).
- **Order of the last runs changed:** `hull-verify` had never run in the game (only the host proof with 27 million segments), so `verify-1` and `verify-2` now come before `walks-1` and `browse-p1`, and before the hand-over.
- **`twin-1` added:** the owner's console runs profile 2 (HDMI frame packing) in all five sessions since 2026-12-21, with Adaptive picture size and exterior range 2048. The run takes the final build, the frame-packed display, all released switch files, the four SPU files and these two. **`split-9` added:** split screen in frame packing.
- New: `run/hullsum.py` (totals of the boat's ray counters).

### 2026-12-22 11:56 CST: opus-work, ray check in the game clean over 2.76 million rays; console-like runs

- **`verify-1`** (RPCS3, 720p, both mods, `count536a`, `hull-verify`, plan `scrape`): 3,960 moves, 2,757,640 segments, all cast, **0 doubts** (no skipped segment hits anything). DONE 135 steps, 0 problems. The target of plan 5.5 (1M rays without a mismatch) is met. Kernel free 50.07 first, 48.95 least, 51.88 last over eight shore rounds. Refused draws: the two known ones and `Invisible water ripple bounds` (a=11 c=98, an invisible helper; 5.35 logs it too, `helm-535`).
- **`twin-1`, `twin-2`**: the owner's console is in frame packing with `adaptive-world-resolution`, and its logs show the world at 1920x1080, 1600x900, 1440x810 and 1280x720. The launcher sets that file with `--resolution On` and deletes it with `Off`, which `go.py` always passed. `go.py` now has `--resolution On`; `twin-1` runs at full size with all other switch files of the console, `twin-2` the same with the adaptive size.

### 2026-12-22 12:01 CST: opus-work, console-like run clean; what the console still visits one by one

- **`twin-1`** (RPCS3, frame packing at full size, `count536a`, both mods, all 11 released switch files, the console's four SPU files, exterior range 2048): DONE 34 steps, 0 problems, 13 pictures right. SPU: 32,762 skin calls, 34,681 pack jobs, 13,955 replay jobs, none failed; right-eye copies 880 / 0, left-eye 738 / 0. Kernel free 49.20 first, 47.26 least, 52.32 last. (`adaptive-world-resolution` was not there in this run: the launcher deletes it with `--resolution Off`.)
- The tooltip of the last item stays on screen after a change of category: 5.35 does the same (`uses-535` and `uses-3`, pictures 2 and 3). Not touched.
- **What the console still visits one by one** (physical PS3, `ORDINARY_TOP` lines of the sweep files): 5.28 without mods 711 us a frame listed, nearly all of it people and creatures (`base_anim`, `base_anim_female`, scamp, mudcrab, shalk, guar, netch), 200 to 400 us for each visit; 5.34 with both mods 1,853 us, of which `base_anim` 1,735. Buildings and furniture hardly appear. So the crowd limits lifted in 5.36 are aimed at the right thing; after the next console session the same list shows what is left. `CULL_SPLIT` means of the 5.28 session: osg_cull 4.0 ms, osg_draw 6.1 ms, cells_ordinary 0.83 ms.

### 2026-12-22 12:24 CST: opus-work, 12:25 Console-like runs done; small map; 720p frame packing

- **`twin-2`** (RPCS3; console's switch files and SPU files, adaptive picture size): DONE 34 steps, 0 problems, 13 pictures right, sizes 1920x1080 / 1600x900 / 1920x1080, copies left 898 / 0, right 879 / 0, no SPU job failed.
- **`pure-7`** (RPCS3; final build, mods exactly as packaged): kernel free mean 54.70 MiB (`still-m7` 55.30, 5.35 49.53), 0 problems.
- **Small map black in places: old, the same in 5.35.** `maps-o1` (5.35) against `maps-n1` (5.36), 25 arrivals each: floor, ground or sea black at 14 and 13 places. The cause is not found: not the texture limit (`deferred=0` everywhere), not the retained store (it steps aside for other cameras). Pictures show the *low* parts missing (terrain, sea, floors), higher objects present; next suspect is the depth buffer of the map's 128x128 target. The pictures are lined up by `run/mapsheet.py OUT.jpg RUN...`. Follow-up, not in 5.36; named in the README.
- **Label corrected:** the emulator's `--display packed` is the **1080p** eye pair at 24 Hz (switches `psreal-pack-check`, `packed-world-raster=1`), the mode of the owner's console. The 720p pair (720P 3D FP / 30), which split screen needs, is `--display packed720 --quality Balanced` (new in `go.py`). `split-9` and `split-10` were stopped by me because they ran the 1080p pair (the page then says "Requires a 720p two-view mode"); not faults.
- Queue now: 94 `split-11` (steered, 720p pair), 95 `shown-fp720`, 96 walks-1, 97 verify-2, 98 pure-0, 99 browse-p1. **Hand over after `shown-fp720`.** Open markers in Tests.md: `<<WALKS>>`, `<<FP720>>`, `<<SPLIT>>`.

### 2026-12-22 12:35 CST: opus-work, 12:37 Last display setting done, release folder finished, hand-over

- **`split-11`** (RPCS3; 720p frame packing, `packed720`, Balanced; steered): SplitscreenMP page names "SimulView, P1 left eye / P2 right eye"; "New from Player 1", started, both walked, tavern, player 2's menu, player 1's inventory window. DONE 28 steps, 0 problems, 1,776 copied draws / 0 different, kernel free least 51.1 MiB. The six saves have their old hashes. RPCS3 shows the left eye only.
- **`shown-fp720`** (RPCS3; every kind of picture in the 720p pair, 1280x1470): DONE 34 steps, 0 problems, 13 pictures right, 412 copied draws / 0 different, kernel free least 48.3 MiB.
- **Release folder finished** (`finish536.py count536a`, 12:34): README.md `4ff4df46...`, Tests.md `b3a0a20d...`, Test-results.json (69 runs), OpenMW-5.36-source.zip (673 files), SHA256SUMS; `sha256sum -c` OK for all six. A rehearsal of the same step lies in `claude/v537/try-finish/` (no use for it).
- README has two new parts: how to start split screen, and the old small-map fault under "Known and unchanged".
- Leftover of my own `split-8`: an empty folder `saves/Player_2` in the emulator's user folder. Move it to `run/out/split-8/left/` when no run is on (Codex's smoke test refuses to start with it there). `go.py` moves files out, not empty folders.
- **5.36 handed over to the owner at about 12:38.**

### 2026-12-22 12:56 CST: opus-work, 12:57 Small map: two causes, first fix built; walks-1 and verify-2 clean

The owner answered at 12:37: **"Fix it in 5.37"** (the small map that is black in places). Two separate faults, both older than 5.36:

- **Fault A, cause proven.** When the map's view holds one object whose shader is not in the port's catalogue (banners, some
  plants, thatch), the resource sink draws it with a substitute since v4.26, but the shader sink above it still counts it as
  left out, and the bridge then throws the whole picture away. Halls 1, 4, 9, 10, 11, 17 in `maps-o1` (RPCS3). The game retries
  a failed picture after 0.25, 0.5, 1, 2, 4, 4 ... seconds, three captures each time, for as long as the player stays.
  Physical PS3: 5.31 with both mods 18 of 28 logged captures failed, one stretch of 125 s; 20261220-234823Z 31 of 60, stretches
  of 50 s and 234 s; 20261220-213540Z 14 of 56; 5.19 3 of 13; none in the 5.28, 5.32 and 5.34 sessions. What the retries cost
  on the console is not proven (the frame table differs by place more than by the retries).
- **Fault B, cause open.** Pictures that are kept but lack floors, ground or sea, while loose things above them are there.
  Ruled out: texture limit per frame (0 deferred in both runs), silent skips in the sink (0 `resource_reject`), stored
  scenery, an old picture. A diagnostic renderer (`claude/v537/map/diag.py`, link `mapdiag537a`, never for a package) lists
  every draw with its depth: run `mapd-1` is playing.

Units for A, each with the shipped object reproduced first: `claude-pose-sink-v537-a` (member 438, says whether the substitute
drew the object) and `claude-shader-sink-v537-a` (member 436, no longer counts such an object as left out; the old count with
`config/local-map-original`). Folder `claude/v537/map/`.

Extra runs of 5.36 (`count536a`, RPCS3): `walks-1` (ten rounds through eight halls) flat: kernel free 54.5 MiB in round 1, 55.2 in
round 10, least 44.8; its 50 "problem" lines are one misspelled hall name in my own list. `verify-2` (all seven boats,
three views each): 1,467,226 rays, 0 deviations, 0 problems.

### 2026-12-22 13:21 CST: opus-work, 13:20 Small map, fault B: lost piece by piece, by texture or mesh, in the emulator; the game sends the same picture

- Links (diagnostic, never for a package): `mapshots537a` (eight raw pictures in a row for every small map, saved as files), `mapboth537a` (the same plus the draw list). Tools in `claude/v537/map/`: `raw.py`, `big.py`, `lost.py`, `traits.py`, `order.py`, `survivors.py`; the run tool has a new option `--emulator Setting_Name=Value` (one emulator setting for one run, put back afterwards) and collects the raw maps in `run/out/NAME/maps/`.
- **Seen in RPCS3 only:** hall 6 is right in pictures 1 and 2 and nearly empty in 3 to 8, with 586 identical draws (same handles, same state, same camera). Seyda Neen, round 1: only the first picture is bad. Whole draws are missing, grouped by texture (one texture per mesh); depth, draw order and program play no part. The same losses at the same place in three runs.
- Ruled out as the cause: asynchronous shader compiling (`mapr-sync`: still there), reordering of GPU commands (`mapr-fifo`: the same losses), depth clear, refused draws, texture limit per frame, conditional rendering (the renderer uses none).
- Next: `mapr-vtx` (emulator's vertex cache off), `mapr-strict`.
- Fault A: map code (game file 18) built, `claude-local-map-v537-a` (object `857ecfd3…`, class size unchanged 88): four rounds with the old rule, from the fifth on (3.75 s) an incomplete picture is shown and the retakes end. Link `mapfix537a` = units of 5.36 + the three map units, running.
- **Memory question of plan 6.4 answered** (`browse-p1`, RPCS3): opening a pack with 240 items makes 15 large buffers, +0.8 MiB live and +1.8 MiB waiting for reuse, with 46 to 48 MiB of system memory free. "No buffer over 64 KiB" is therefore not met; harmless.
- `pure-0` (Balmora, mods off, final build, RPCS3): 61.01 MiB free, with both mods 54.70 (`pure-7`): the mods take 6.3 MiB there.

### 2026-12-22 14:02 CST: opus-work, the owner's two inventory faults, a third one, and the order to stop after 5.37

**The owner's words (newest first)**

- "well no go ahead and do the two hour soak and trial of the low memory but stop after 5.37" and, just before, "pause after completing 5.37". So: 5.37 with the soak and the low-memory trial, then stop. Nothing of 5.38 or the older plan items is started without a new go.
- About 13:21: "1. i cant share with companions in the new inventory interface, as when i drag n drop an item it dissappears..maybe bc they are using the old one? 2. i need for the functionality of the new inventory interface to all be mapped appropriately, as pressing square no longer takes all items".

**Three faults of the new inventory in 5.36**

1. Companions (RPCS3, run `share-0`, link `count536a`): the player's side was the mod's window, the companion's side the game's own, because the port makes that window on demand and the Lua window list never heard of it. The two do not share a carried item. Over the old window the icon is not drawn; Cross beside it drops the item on the ground at the player's feet (Colovian Fur Helm, Common Pants: seen lying there). Nothing was destroyed.
2. Square: the mod's own defaults (Square = pick up, take all only on R3, which a Move + Navigation player does not have). Console logs show the owner plays with that profile (`move_game_sample ... profile=1 ... nav=1` in every pull looked at).
3. Found on the way (RPCS3, `uses-536b`): with the D-pad, Cross did nothing in these windows unless the pointer rested on the list.

**The game's own menus as the reference** (RPCS3, run `own-1`, 40 steps, 0 problems): they begin on the chest's, merchant's and companion's side; Cross takes, puts, buys, sells, gives; Square empties a chest from both sides and makes the offer at a merchant; Square drops in the own pack. 5.36's README is wrong about the merchant's side and says too little about companions: to be corrected in 5.37's.

**Built so far for 5.37**

- `claude-windows-v537-a` (member 56, object `6134a67b...`, takes the place of `claude-windows-v536-a`, whose object came back first): the companion's window is known to the scripts before it exists, can be switched off, and its Close button leaves as Circle does (a companion who would lose asks first); Circle closes a count prompt or puts a carried item back before it closes the window. Way back: file `config/companion-window-original`.
- Test link `share537a` = 5.36's units with this one and the three small-map units.
- Next: the mod's scripts (`claude/v537/mods/`): one table for actions and hint bar.

### 2026-12-22 14:53 CST: opus-work, 14:55 Vivec: cause and change built; new buttons tested in the pack and at a chest

**Owner's question 14:13** ("how do you even drop items with the new inventory? we need to remap things"): answered; 5.36 has no drop button, 5.37 gets Square. **Owner's request 14:25** ("lastly, lets try and get vivecs large structures to load in more timely ..."): added to 5.37.

**Vivec, cause (physical PS3 logs, `20261220-234823Z` session log seq 1820/1844, plus reading the source):** `updatePs3ExteriorReferenceResidency` ranks a reference that was never loaded by the distance to its origin. At the owner's view distance 5,165 things are loaded within 5,933 units; a canton reaches 4,710 units from its origin and stands 6,400 to 7,600 units from the next one, so the neighbour is outside the range although its wall is a few hundred units away; only the slow "projected" path can pick it. On the console `ex_vivec_c_02` came 11.2 s after the loading screen with its wall 1,513 units away, with 25.4 MiB kernel memory free. Waterfalls and supports have their origins near and come first.
**Change (`claude-scene-v537-b`, built, 5.36's object reproduced first):** a static that reaches 1,024 units or more (capped at 4,096) is ranked by its edge from the start, counts for the arrival screen, and goes before small distant scenery. Switch back: `config/large-scenery-original`. Session log events `exterior_large_resident`, `exterior_large_collision` for structures of 2,048 units or more, written with and without the switch.
**Link `large537a`** (rc 0): `share537b`'s units with that scene. Load kinds of `claude-windows-v537-b` and `claude-scene-v537-b` equal to the ones they replace, except three more `lwarx` in the scene (already in v537-a, atomic counters). Small map: the two extra `lwa` read an `osg::Image`'s members in main memory: fine.
**Buttons (RPCS3, DualShock 3):** `btn-pack1` (85 steps, link `share537b`) and `btn-chest1` (87 steps, link `large537a`): 0 problems, every button did what the bar says: drop, favorite refused, equip, drink, eat, carry, put back, sort, tabs, pointer on and off; take one / some / a whole stack / all, put in, use from the chest, corpse with Dispose, plant without "Put in". Faults found in my scripts and fixed: after Circle the item put back was missing from the own list until the window was opened again; description in the corner over the first rows, and missing after a second opening.
**Tools:** `go.py --controller MoveNav --pad` plays the owner's controllers (fake wand on port 7, Navigation on port 1), segments NAV/WAND; plan `movelive`; `plans.py` has `buttonspack buttonschest buttonstrade`; dumps print the pointer and whether a description shows.

### 2026-12-22 15:01 CST: opus-work, merchant and companion played with a DualShock 3, small-map checks, view distance of the test runs

All RPCS3, link `large537a`, unless another class is named.

- **`btn-trade1`** (`--mods 537 --mask 1 --plan buttonstrade --pad`, 99 steps, 0 problems): buying and an accepted offer (38 gold; an accepted offer closes the trade window, as in the original game), taking from a companion through the new windows, count prompt with Cross = OK, Square picks up and puts into the focused window, Circle closes; at a pocket Square does nothing. The steps drifted after the first count prompt, so selling, changing the offer, giving to the companion, carrying to the other side, Circle putting back to the companion, R3 and Stats were **not** reached. The new plan `buttonsshare` covers them (`btn-share1`, queued 14:59).
- **Open fault:** after an item was carried, the next windows opened with the pointer on and no row selected (`at=nil` at `stats-closed` and `pocket`, picture 20). No Lua error in the log. `go.py --trace` now prints which line of `ps3buttons.lua` switches the pointer.
- **Changed after that run** (`claude/v537/mods/new/ps3buttons.lua`, not run yet): Circle puts a carried item back and the own list shows it again; the description comes back after a second opening; a carried item goes with the D-pad's selection when two windows are open (L2/R2 changes the side, Cross puts it into the focused window), only out of the own pack the pointer comes on; the bar says "Other side" while carrying.
- **Small map, two more causes excluded:** `mapr-vtx` (vertex cache off) and `mapr-strict` (strict rendering) still show incomplete first pictures.
- **Load-kind comparison** of `claude-scene-v537-b` and `claude-windows-v537-b` with the objects they replace: same counts of `lha`, `lwa`, `lvx`, `stvx`, no `lvlx`/`lvrx`. The two extra `lwa` in the small map's `LocalMapEnd::operator()` read `osg::Image` members in main memory. Pass.
- **`go.py`: the default view distance was already the owner's 5165**, not 6144 as an older note says (the route runner has it in its launcher call). `--view` works now. `vivec-1` was only the failed start; `vivec-a1` = new loading order, `vivec-b1` = with `large-scenery-original`.

### 2026-12-22 15:11 CST: opus-work, Vivec: the owner's fault reproduced in the emulator, and gone with the new loading order

RPCS3, link `large537a`, plan `vivec` (six arrivals out of a house, looking at a neighbouring canton, then a flight over the city), view distance 5165. `vivec-a1` = new order, `vivec-b1` = the same link with `large-scenery-original`. Tools: `claude/v537/scene/vivecmp.py`, `longframes.py`.

| | old order | new order |
| --- | --- | --- |
| Arrival by silt strider: Foreign Quarter (`ex_vivec_c_02`, middle 7,886 units away, wall about 3,800) | **never loaded in 20 s**: only waterfalls and supports, as the owner describes | there 0.5 s before the loading screen closes |
| The other five arrivals | nearest canton there in time | nearest canton there in time |
| Loading outdoors at the arrivals, s | 1.94 1.15 1.28 1.66 2.13 1.91 1.91 | 1.85 1.52 1.30 1.91 2.37 2.26 2.38 |
| Flight (no walls of cantons missing in either) | loaded 2,400 to 3,400 units from the wall later | loaded as soon as the wall is within 5,900 units, before the fog lets it through |
| Least free system memory, MiB | 52.8 | 52.4 |

- The loading screen takes about 0.2 s longer on average (emulator).
- Picture for the owner: `claude/v537/scene/vivec-before-after.jpg` (sent 15:10).
- The list of long frames is full after about 610 lines, so the flights cannot be compared with it.
- `refused_draw` lines with reason 516 (banners, leaves, plants) are the known substitutes for unknown shaders since v4.26, also in every console log: harmless. That explains the "refused draws: 2" of my earlier runs.
- **Small map, fault B again:** in the old and the new run some maps are black in places (`fly10` new, `strider` old), and never at the same place in both. The raw pictures (`mapr-*`) show that the missing ground was not drawn at all (still the clear colour with full opacity). New unit `claude-local-map-v537-b`: a picture with untouched pixels is taken again on the next frame, and the one with more on it counts; outdoors a complete picture has none, so nothing is added there. Links `full537a` / `full537b` (everything of 5.37 plus the four memory items) are being made: `claude/v537/links/run_full.sh`.

### 2026-12-22 15:24 CST: opus-work, Companion sharing works in both directions (RPCS3); small map: a second reason for thrown-away pictures; everything of 5.37 in one link

- **`btn-share1`** (RPCS3, `large537a`, DualShock 3, plan `buttonsshare`, 99 steps, 0 problems): merchant: sell (gain 32), offer raised with R2 + D-pad right to 37, Square offers, refused offer leaves the window as it is. Companion: take 2 of 3 potions through the count prompt, give the sword (the companion puts it on), pick up the helmet with Square, L2/R2 takes it across, Cross puts it down (worn), pick up the companion's sword and put it back with Circle (worn again), R3 takes off trousers, Triangle shows the stats, Circle closes them and then the window. The own pack afterwards has a selected row and its description: the pointer that stayed on after a carry is gone (`M.opened()` sets it at every opening). Pocket: own side "Put in" is the mod's own planting feature.
- **`btn-more1`** (RPCS3, running, plan `buttonsmore`): Calvus Horatius with a loss of 40: Circle shows the game's warning above the windows, D-pad moves between its two buttons, Cross on "Return to Companion Share display" goes back, and nothing was taken by that press.
- Host tests with the scripts of `stage-t3`, 3 seeds each: category, inventory, list, scroll, tooltip **and grid** pass (the grid result had not been seen before).
- **Small map, a second reason for thrown-away pictures** (`maps-a1`, RPCS3): in "Vivec, Guild of Mages" four rounds of three pictures were thrown away although no shader was refused. The drawing bridge itself leaves out one object there (`refused_draw` code 22 = depth writing switched off, a rule since the start of the port), and that counts as incomplete too. **Physical PS3:** all sessions with code 22 in the log have many thrown-away maps (38 of 78, 16 of 33, 14 of 56, 31 of 60, 18 of 28), sessions without it 0 to 2 of 10, with exceptions before 5.28. Until now unit -b showed such a map after about 4 to 8 s, 5.36 never.
  New unit `claude-local-map-v537-c`: from the third round on (0.8 s after the first) pictures with something left out count; the fullest of the three is shown; a picture with nothing on it still does not count.
- **Links** `full537a` / `full537b` (rc 0, proof of the compact table passed: 1,310,720 bytes saved): everything of 5.37 plus the four low-memory items, with map unit -b. `full537c` / `full537d`: the same with map unit -c, being made (`claude/v537/links/run_full_d.sh`). Package candidate: `full537d`.
- Load kinds of the added units against what they replace: nothing new in functions that can meet video memory (`load-kinds-full537.log`, `load-kinds-queue-535.log`, `load-kinds-map-c.log`; `finish()` reads `osg::Image` members in main memory).
- Queue of the low-memory trial: `claude/v536/run/queue-full.txt`. `full-s7` (120 s) ended before the game started, because a new program is translated by the emulator first; again as `full-s7b` with 170 s.
- Release drivers for 5.37 written: `claude/v537/release/{package537,finish537}.py`; dry run with `large537a` passed (342 mod files, 18 differ from 5.36, one new).

### 2026-12-22 15:33 CST: opus-work, The low-memory program stopped at its start; Move test in the emulator needs the fake camera

- **Fault in my own unit `claude-functions-v537-a`** (all links with it: `lean537a/b`, `full537a` to `full537d`): the program ended about 9 s after its start with `std::system_error: Invalid argument`. The first script state belongs to a static object of `adapter.cpp` and is made before main; `__wrap_lua_pushcclosure` wrote its log line there, and the log's lock did not exist yet. Found with the call stack in `RPCS3.log` and `claude/v537/opd/where.py LABEL ADDRESS...`. `full-s7`, `full-maps`, `full-maps2`, `full-s7b`, `full-s0`, `full-ou720` therefore hold no result (their records say "0 problems", because the log has only three lines). `full-start-c` shows the same with the plain table, so the small descriptor table is not the cause.
  Fix: the line waits until 4,096 of these calls were made. Unit `claude-functions-v537-b`, links `full537e` (plain) / `full537f` (package candidate), script `claude/v537/links/run_full_f.sh`.
- 5.36 and the links tested so far for the buttons, Vivec and the map (`share537b`, `large537a`) do not have this unit.
- **`btn-more1`** (RPCS3, `large537a`, 110 steps, 0 problems): Calvus Horatius: warning at a loss, D-pad to "Return", back without taking anything; all of a stack with R2 + Cross; the category follows on both sides; the icon grid follows the D-pad; giving skooma raises his profit to 546, so he leaves without a warning. Merchant: a favourite is refused with a message, a much too high offer is refused and the window stays, buying closes the window, the next opening starts right. Pocket: the count prompt comes up and Cross takes.
- **`move-1`** (RPCS3, `large537a`, Move + Navigation, gyro mode): the Navigation controller's D-pad works. The emulator's fake wand delivers no rotation data without a camera, so the pointer stays in the middle. New option `go.py --camera` (fake camera).

### 2026-12-22 15:52 CST: opus-work, The wand's Square, Triangle and Select now reach the new windows; the low-memory program runs

- **Low-memory program starts.** `full537f` (with `claude-functions-v537-b`, which writes no log line before main) reaches the game. `full-t7` (both mods, standing in Balmora, RPCS3): 59.1 MiB of kernel memory free, 5.36 had 54.7 to 55.3. No fault in the log. `full-t0` (mods off) and the queue behind it are running.
- **Found: a menu got only T, the Move button, Cross and Circle of the wand** (`Ps3OpenMwInputRuntime.cpp` gives a menu x, y, select, cancel). Square, Triangle and Select could only come if the system lists the wand as a second pad that SDL opens. In RPCS3 the pad of the fake wand is hidden from the game, so nothing came (`mlive-1`: D-pad selection plus the wand's Square drops nothing, T picks up). Physical PS3: `openmw-wp1159.log` of all 66 pulls since 2026-12-02 names at most one "Detected game controller" at the start, though most sessions have a wand (port 6 or 7) and a Navigation controller (port 5 or 6, counted from 0). The list is only written at the start, so this does not prove that the wand is never listed; the owner says that Square did take all in the old window. Therefore a way that works in both cases.
- **Change:** `claude-wand-runtime-v537-a` (link slot 133, hands out the buttons it samples anyway, no GEM call added), `claude-wand-manager-v537-a` (member 44, sends Square, Triangle and Select as pad buttons X, Y, Back while a window of the scripts is open, unless SDL has opened a pad with the wand's product number), `claude-windows-v537-c` (says whether such a window is open). Switch file `config/wand-buttons-original`. The hardware log gets `wand_menu_button buttons= pad= off=` at each press: the next console pull will show whether the console lists the wand. `ps3.lua` drops a second X, Y or Back within 0.125 s on Move profiles. Sources, builders and test in `claude/v537/input/`.
- Host: logic test 200,000 random frames; the replayed sampler came out as the shipped object before the change; load kinds of all three units unchanged (`logs/load-kinds-wand.log`); the six script tests pass with `stage-t4`.
- `cam-1` (emulator with its fake camera): the game falls back to the DualShock 3 profile, useless. The fake wand has no gyro data either, so the pointer stays in the middle: new test step `under` moves the window under the pointer. Plans `movehands`, `moveshare`; `go.py --wand-pad` lists the wand as a second pad as well (player 2, product 0x03d5).
- Link of `full537g` (plain) and `full537h` (compact table, package candidate) is running: `claude/v537/links/run_full_h.sh`, log `logs/run-full-h.log`. `queue-full.txt` goes on by itself after it (Move tests first).

### 2026-12-22 16:06 CST: opus-work, Package candidate full537i linked; the owner's controllers work in the own pack and at a chest (RPCS3)

- **Links.** `full537g` (plain) and `full537h` (compact) linked. The proof of the compact table stopped at "Unverified branch via 0x10200": in the plain twin the table of far jumps lies more than 32 KB from the TOC pointer, so the linker used its four-instruction form. `claude/v537/opd/compact.py` now verifies that form too (slot inside `.branch_lt`, right target); the comparison counts both forms as one kind. Linked again with the new tool as **`full537i`** (ELF identical to `full537h`, `a682005436b30a29`), proof passed: 783,446 calls and 136,620 stored addresses name the same functions, 1,310,720 bytes less. **Package candidate: `full537i`**, `run_full_i.sh`.
- **RPCS3 `hand-1`** (`full537i`, Move + Navigation, 106 steps, no fault in the log): the wand's Square drops the item under the pointer and takes all at a chest, T and the Move button pick up, T puts down, Circle puts back / cancels / closes, Cross equips, takes and puts in, the Navigation's Cross uses the item the D-pad selected, Triangle marks and unmarks, L1 changes the category, the wand's Select changes the side. The bar at the bottom fits each case (`run/out/hand-1/sheet-1.jpg`). `wand_menu_button` lines have `pad=0`: in RPCS3 the game does not see the wand as a pad.
- **RPCS3 `full-maps3`** (`full537f`, map unit -c): all eight outdoor maps complete (5.36: gaps at four). Halls: 1, 3, 6, 7, 11, 14, 17 now shown; **4, 5, 8, 9, 10 still black**, hall 5 was visible before. 2 rounds thrown away (5.36: 20). Sheet `claude/v537/map/maps-o1-n1-a1-f3.jpg`. Raw pictures of `mapboth-1` show no "touched but black" pixels, so the rule "fewest untouched pixels" is right; the three quick pictures were all empty. Diagnosis link `mapslow537a` (three pictures at once, five more 25 frames apart, `edits.shots_slow`, unit `claude-local-map-v537-shots-b`): does a later picture get it right?
- **Stored settings:** the owner's console has 5.36's buttons stored (the game writes all mod settings when the Options window closes). The exchange of that pair in `ps3buttons.lua` (`syncBinds`) had never met a stored file. New plans `storing` (5.36's mods write the file) and `stored` (5.37 starts on it, `go.py --storage FILE`), queued as `store-1`.

### 2026-12-22 16:09 CST: opus-work, First sharing run with the wand stopped by a mistake in the test

- **`mshare-1`** (`full537i`, Move + Navigation) ended at step 33 of 126 by itself: my plan pressed Circle to put back an item that was not carried, and Circle closed the window. Before that: carrying to the companion with T works (the companion has the item, the player's load falls). **T held down all the way like a mouse drag does nothing**, the item stays with the player, as in the game's own windows, which also want one click to pick up and one to put down.
- In its pictures the bar shows the player's side although the pointer is over the companion's window. That is the test: the windows take the focus when the pointer moves onto them, and the fake wand's pointer never moves. The test step `under` now passes the focus on itself. `mshare-2` repeats the run.

### 2026-12-22 16:25 CST: opus-work, Small map: a finished picture is lost when its texture lands where the drawing surface was

All RPCS3.
- **Raw pictures again (`mapslow-1`, eight per arrival, the first three on consecutive frames, then 25 frames apart; `claude/v537/map/slow-corner.jpg`):** in 16 of 17 halls one of the first two pictures was complete (the fourth, "Vivec, Guild of Mages", is refused by the bridge). Later pictures are sometimes good and sometimes not. So waiting longer is no cure and the planned later look (unit -d) is dropped.
- **The black maps on screen are a second fault.** `mapboth-1`: halls 6, 7, 17 had a complete last picture, it was published, and the screen showed black. `full-maps3`, `mapstep-1`, `mapstep-2`: every hall whose round ended after two pictures is right, five of seven (`full-maps3`) and five of five (`mapstep-1`) of those that needed three are black; a step on foot changes nothing; `gui-walk-all` changes nothing (my 5.05 layer change is not the cause).
- **Cause (inferred from the code and these patterns):** the device takes two blocks of video memory for every map picture and gives them back at once (`beginLocalMap`/`freeLocalMapTarget`). The published picture has exactly the size of one of them, so the interface's texture is put where the surface was. RPCS3 then shows what it remembers of the drawing surface, i.e. the last picture drawn, not the one written there. Memory on the console has no such second copy; whether the console ever showed the fault is unknown.
- **Change:** unit `splitscreen-device-537-map-a` (`claude/v537/map/build_device.py`): the surface stays (128 KB at 128x128, 205 KB at 160x160, video memory), taken once. `config/local-map-original` gives the old handling back. The shipped device came out byte for byte first; load kinds: one `lwa` fewer, nothing new.
- Links `full537j` (plain) and `full537k` (compact) = `full537g`/`i` with this unit; tests `mapkeep-1` (the five halls) and `maps-j1` (all 25 places) next.
- **`mshare-2`** (Move + Navigation): companion both ways with T, with Cross, with Square, Triangle = stats: right. In the game's own warning box the wand has to point and pull T: the Navigation's Cross clicks at the pointer there, as in every box of the game. The mod's bar lay over the box's own hint: fixed in `ps3buttons.lua` (`stage-t5`: no bar while a box of the game lies on top); six host tests pass.
- **`count-1`** (67 steps, 0 problems): the count prompt with the wand: five of seven, carry three of four, cancel, smallest count, single scrolls dropped.

### 2026-12-22 16:31 CST: opus-work, Links full537j and full537k; merchant and mercenary

- **`full537j`** (plain, ELF `b2736f112c149a9f`, EBOOT `6920a715fc20a136`) and **`full537k`** (compact, ELF `0d6200906ffe6342`, EBOOT `fc4ab98cd65b8aec`, 16,496,608 bytes) linked and verified at 16:30. Proof of the compact table: 108,242 records, 54,268 kept, 136,620 stored addresses, 1,310,720 bytes saved. `full537k` is the package candidate (logs `run-full-k.log`, `link-full537{j,k}.log`).
- `mtrade-1` (RPCS3, Move + Navigation, 44 steps, 0 failed): Cross buys, T sells, T on Max raises the offer to all the merchant has. The offer with Square was refused rightly (the spear sold is worth more than the merchant's 600 gold). The pictures came too late to show the message, so `moffer-1` repeats it with an offer that is taken, one the merchant cannot pay and one he refuses.
- `quit-1` (RPCS3, DualShock 3): the warning box shows its own "OK" again (the mod's bar steps aside), Cross on "Let the mercenary quit" closes the window, and sharing with him opens again afterwards.
- Queue extended: `moffer-1`, `switched-1` (all six switch files of 5.37 at once), `stored-1`; everything after `store-1` runs on `full537j`/`full537k`.

### 2026-12-22 16:34 CST: opus-work, The companion window's Close button: a second click cannot open the game's warning twice

- **Found while reading an error in `mshare-2`** ("Trying to add same delegate twice"): the test script had closed the window by command while the mercenary's warning was open. The engine cannot open the same warning twice. A player cannot get there with Circle: the box is modal, and the exit is not called under it. With the mod's own **Close** button a second click within about two frames could: my engine switch `Ps3Exit` (5.37, unit `claude-windows-v537-c`) looks at the list of modal windows, and the game's message boxes are not in it. That would have been an uncaught error in the main loop.
- **Fix in the script** (`ps3buttons.lua`, `M.leave`): a second click within one second, or while a box of the game lies on top, does nothing. New stage `claude/v537/work/stage-t6`; all six script tests pass again (`logs/host-t6-*.log`). No new link needed.
- Tests queued: `box-1` (DualShock 3: every button while the warning is open), the end of `moffer-1` (the same with the wand), `closing-1` (T pulled very fast on Close).

### 2026-12-22 16:58 CST: opus-work, The DualShock 3's pointer in every window; small map solved in the emulator

Owner's word about 16:36: "check and ensure that the mouse cursor also works via the ds3 on every screen where relevant, especially the main menu, pause menu, inventory". Part of 5.37.

**What was found** (RPCS3, `padtour-1` and `padhand-1` on `full537k`, and the source): the title and pause menu have a stick pointer since 3.96; map, magic, stats, journal, quick keys, race, birth sign, class list and review show one; message boxes, resting, travel, training, spells, repair, level up, persuasion, confirmations, quick key assignment and two class boxes switch it off (`mDisableGamepadCursor`). Every click made the pointer vanish, after a box over the pause menu Cross went on clicking at the invisible place (picture `padhand-1/live/08` to `10`: "Continue" lit, Cross opened Mod Config).

**The change** (`claude/v537/pointer/`): `PadPointer.hpp` (rules; host test `test.cpp` passed with 400,000 random events), `edits.py`, `build42.py`, `build44.py`. The left stick brings the pointer up in every window, Cross clicks there, it stays after a click, the D-pad puts it away. Until the stick is pushed nothing is different. A DualShock 3 beside a wand gets the pointer until the wand moves 2 % or a button of it is pressed. Switch back: `config/pad-pointer-original`. In split screen player 2's events never reach this code (`GuestInput.cpp`, `__wrap_SDL_PollEvent`).
Units: `claude-pad-pointer-v537-a` + `claude-wand-manager-v537-c` in `full537l` (plain) / `full537m` (compact), 16:58, for the first tests; `claude-pad-pointer-v537-b` + `claude-wand-manager-v537-d` (a window closed and opened again with the stick held) for the final link. Load kinds: no new kind.
Runs: `padclicks-1` (each window has to close by a click; steered by `run/aim.py`), `padhand-2` (title screen, by hand), then the rest of `queue-full.txt`.

**Also done before**: `hand-pad` (wand that is also a gamepad: each button acts once), `store-1` (a stored settings file of 5.36 for `stored-1`), `mapkeep-1` (`full537j`: all seven halls of the check show their map, also Vivec's Guild of Mages: the freed picture surface was the cause, the device keeps it now).

### 2026-12-22 17:21 CST: opus-work, Pointer clicked through the game's windows; links full537p and full537q

**The pointer in the title screen** (`padhand-2`, `full537m`, RPCS3, virtual DualShock 3, steered by `claude/v536/run/aim.py`): title menu, Options (two clicks at one spot count twice: On, then Off), Load, Mod Config, the Save window all take the pointer. The question "The currently selected master files and plugins do not match" did not: the game asks it in a loop of its own that never moves the pointer.

**Added:** `padPointerWaits` (that loop moves the pointer too, and a click there is released properly). Units `claude-pad-pointer-v537-c`, `claude-wand-manager-v537-e`; no new kind of memory load (`logs/load-kinds-pointer42c.log`, `load-kinds-pointer44e.log`); host test passed again.

**`padclicks-2`** (`full537o`, 73 steps, 0 problems): each window opened by the test and closed by a click of the pointer: Rest (28 s, two clicks on the hours arrow = 1 hour to 2 steps), Quick keys, Level up (three attributes picked, Done), Travel, Training, Spell buying (Frostbite bought), Repair by a merchant (sword repaired, gold 99 -> 88), Enchanting, Spell making, Dialogue (topic, Persuasion opened and cancelled, Goodbye). The journal was missed by my tool (locked log file), not by the game: to be repeated.

**Links:** `full537n`/`full537o` (pointer -b), **`full537p` (plain) / `full537q` (compact) = the package candidate**: ELF `7ea64e1fc7f39de2`, EBOOT `592fd650cb2a0950`, 16,499,280 bytes; proof: 108,246 records, 54,268 kept, 136,620 stored addresses, 1,310,720 bytes saved. 26 units (`claude/v537/links/run_full_q.sh`).
Runs still to come on `full537q`: `padclicks-3`, `padhand-3` (the waiting question), `padstock-1` (the game's own inventory), then the rest of `queue-full.txt`.

### 2026-12-22 17:31 CST: opus-work, Pointer: item windows, warning, the waiting question; one script fix

**`padclicks-3`** (`full537q`, 63 steps, 0 failed, RPCS3): Alchemy (an ingredient put in by click), Repair (tool box opened and cancelled by click), Book (Next), Scroll (Close, 14.9 s), the mercenary's warning ("Return to Companion Share display" clicked; Cross beside the buttons does nothing any more, "Let the mercenary quit" was lit). Recharge did not open (needs a soul gem that holds a soul). The character windows passed while I was reading code: they had the pointer in `padtour-1`, clicks still to come.
**Found there:** after the warning had been answered with the pointer, the inventory scripts still took the pointer for active while it was out of sight: the first Cross clicked at an unseen place, and the last item's description stayed in the corner. **Fix in the scripts** (`ps3buttons.lua`, `M.frame`): when a box of the game goes away the selected item counts again; while it is there the description is taken away and the game has the pointer to itself. New stage `claude/v537/work/stage-t7`, six script tests passed (`logs/host-t7-*.log`). No new link. To be proven in `padmine-1`.
**`padhand-3`** (`full537q`, title screen): the question asked while a save loads takes the pointer now: stick, click on Yes, the load goes on.

### 2026-12-22 17:47 CST: opus-work, Pointer: new windows, the game's own windows, one script fix proven

The owner asked at 16:36 that the pointer work with a DualShock 3 on every screen that matters. Played by hand with `claude/v536/run/aim.py` in RPCS3 (720p, a virtual DualShock 3) on `full537q`.

**Two corrections to the entry of 17:21**
* Resting: the picture after the two clicks still shows "1 Hours". The arrow of the hours is not proven yet (Cancel is); `padlast-1` does it again.
* The spell bought was Fleabite for 8 gold, not Frostbite: 99 gold before, 91 after the spell, 88 after the repair.

**`padhand-3`** (title screen, no plan, exit 0, 0 problems): Continue; the question about missing files while the save loads takes the pointer (Yes clicked, the load goes on); pause menu: Exit, No, then D-pad and Cross open the lit entry.

**`padclicks-3`** (DONE): four problem lines "Creature 'Empty{}' not found" come from the test script, which opened windows for an item that was not there yet. Nothing else.

**One script fault found and fixed** (`claude/v537/mods/new/ps3buttons.lua`, function `M.frame`): after a box over the new windows the scripts still believed the pointer was up, so the first Cross clicked at a place nobody saw, and the last description lay in the corner. When a box opens, the description goes; when it closes and a gamepad is in use, the selected item counts again. Stage `claude/v537/work/stage-t7`, six script tests with two seeds each pass (`claude/v536/logs/host-t7-*.log`).

**`padmine-1`** (new scripts, DONE, 0 problems): journal closed by click; own pack: Cross on an item takes it off, Square drops the one under the pointer, a category, the Magic tab; chest: Cross takes and puts in, R3 uses; companion: Cross takes, "Return to Companion Share display" by click, then the first Cross takes the selected item and its description stands beside it = the fix is proven. The merchant part of this run is void: my plan had closed the mercenary's window by command, his warning stayed on top. `boxpack` now lets him go first.

**`padstock-1`** (inventory mod off, mask 2, DONE): the game's own inventory (dagger equipped, category, Magic tab), chest (sword taken, shoes picked up on the pointer, Close), merchant (sword on the list for 38 gold, Cancel).

Still to click: hours arrow, alchemy Cancel, book Close, the four pages for making a character (`padlast-1`).
Queue: `claude/v536/run/queue-full.txt` lines 41 on; after the hand-over `full-uses`, `hand-q1`, `full-helm`, `full-browse`, then the soak.
The owner was told at 17:35: ready around 7:15 pm.

### 2026-12-22 18:05 CST: opus-work, Pointer: last windows by hand; a lifted item stays at its row (scripts only)

- **`padlast-1`** (RPCS3, `full537q`, DualShock 3, by hand with `aim.py`, 36 steps, 0 problems), pictures `run/out/padlast-1/live/`: alchemy Cancel, book Next and Close, merchant in the new inventory (Glass Cuirass on the list, Offer = "I cannot afford this transaction.", the window stays; Cancel), class box Back, race (Nord) and Back, class (Bard) and Back, birth sign (The Mage) and Back. All by click. The recharging window opened with a filled gem and showed the pointer; its Cancel could not be judged, because the class box left by the page before lay over it (test-made). The 14-pixel hours arrow of the rest window was missed again by the test's own aim (818,371 instead of 810,379).
- **`moffer-1`** (Move + Navigation, fake wand, 69 steps, 0 problems): offers taken (99 -> 63 gold, then 88); "Max" refused with "Your offer is refused." (picture 05-greedy); Circle, Square and Triangle do nothing while the mercenary's warning is open.
- **`closing-1`** (Move + Navigation, 24 steps, 0 problems): T on Close closes; six fast pulls open the warning once.
- **`boxpack-1`** (DualShock 3, 124 steps, 0 problems): nine buttons in the warning do nothing, "Return" takes no item, the mercenary let go, then the own-pack steps as in `btn-pack1`.
- **Found in `boxpack-1`, own pack:** R3 ("Pick up") switched the pointer on by itself. Before the stick had been moved, the lifted item and its description hung in the upper left corner, and after Circle ("Put back") the pointer still counted as active there, so the next Cross hit nothing. Same in the first 5.37 build (`btn-pack1`), so not caused by the pointer change. Fixed in `ps3buttons.lua` only: the lifted item stays at the selected row until the left stick brings the pointer. Six host tests pass with `work/stage-t9`; check in the emulator: `lift-1`.
- **`stored-1`** (running): with the settings file 5.36 had left, the old pair is exchanged once at the start (`BINDS start c_Activate=RightStick c_TransferAll=X c_Favorite=Y layout=true`).
- Package dry run with `full537q` passed (exit 0). `split-q1` (split screen by hand) was added to the queue.

### 2026-12-22 18:12 CST: opus-work, Stored buttons: switching the layout off did not work, corrected (scripts only)

- **`stored-1`** (RPCS3, `full537q`, DualShock 3, settings file left by 5.36, 78 steps, exit 0). Right: at the first start the old pair is exchanged once (Square = drop), the player's own buttons stay (Square = favourite, Triangle = drop). By click: the bar of the rest window takes 1 hour to 12, then 17, Cancel closes.
- **A fault of my scripts, found by it:** with "PS3 button layout" switched off, the stored pair was not exchanged back ("Storage handler shouldn't change the storage section it handles"): Square and R3 stayed exchanged until the next start. Corrected: the exchange waits for the next frame (`player.lua`), and a mark (`b_Ps3Pair` in the section Misc) says which layout the pair belongs to, so a pair set by hand is never exchanged again. New host test `claude/v537/mods/host/binds_test.lua`: 21,008 checks in 1,000 random sequences, no write inside a handler. Emulator check: `stored-2`, with the options page itself by hand at the end.
- **`lift-1`** (DualShock 3, 43 steps, 0 problems): R3 in the own pack hangs the item beside its row (picture 01), Circle puts it back, the next Cross uses the selected row; after a push of the stick the pointer carries it. The recharging window's Cancel and the rest window's Cancel by click.
- Script stage now: `claude/v537/work/stage-t10` (six older host tests pass with it as well). `go.py --mods 537` and `package537.py` take the scripts from `make537.py`, so both fixes are in every later run and in the package. The program (`full537q`) did not change.

### 2026-12-22 18:23 CST: opus-work, Small map right at all 23 places on the package build; stored buttons right

- **`stored-2`** (RPCS3, `full537q`, scripts with both corrections, settings file of 5.36, DualShock 3, 79 steps, 0 problems): exchanged once at the start; layout off = Square picks up (5.36), on again = drops; own buttons stay. On the options page by hand (Options, Scripts, Inventory Extender Redone settings, Keybinds): opened, scrolled by clicks into the bar, "PS3 button layout" switched to No by click; afterwards `c_Activate=X c_TransferAll=RightStick layout=false` and Square picks up. Pictures `run/out/stored-2/live/`. The README had named Mod Config as the way to that page: corrected.
- **`maps-q1`** (RPCS3, `full537q`, 23 arrivals, 47 steps, 0 problems): **all 23 small maps are right** (picture `run/out/maps-q1/mapsheet.jpg`, 5.36's `maps-n1` above it). Pictures thrown away: 5.35 24 of 49, 5.36 20 of 46, 5.37 2 of 33 (both in Vivec's Guild of Mages, third try kept). Substitute draws 21 in both 5.36 and 5.37.
- The owner's console has `controller menus = true` too (pull 20261222-033220Z), and the menu reads the wand before the owner's own Move button files are applied, so neither changes the buttons in the windows.
- Queue order changed: `full-720`, `full-ou720b` and `full-spu` run after the hand-over (720p and 720p over-under are covered by other runs; `full-twin` has the four SPU files on).

### 2026-12-22 18:23 CST: opus-work, Settings page: both ways exist

- Correction to the entry before: the settings page of the inventory mod is reachable both ways, Mod Config and Options, Scripts. The README names both now.

### 2026-12-22 18:38 CST: opus-work, Low-memory trial: Vivec, saving and loading, boarding

Class: RPCS3, 720p, link `full537q`, both mods, exit 0, `DONE`, 0 problems, 2 refused draws (the known substitutes) unless named.

- `full-vivec` (62 steps): Foreign Quarter 0.4 s before the picture, other large buildings 0.5 to 2.1 s; loading outdoors 3.0, 1.5, 1.2, 1.1, 1.7, 2.0, 1.8, 2.2 s; free system memory least 57.9, last 68.3 MiB (`large537a`: least 52.4). Ten refused draws. Pictures at 1 s equal those at 20 s.
- `full-loads` (six rounds of saving and loading at the helm): before 51.63, rounds 50.07, 49.88, 49.01, 49.57, 48.76, 49.88, end 48.13, least 46.38. 5.36 (`loads-1`): 49.76, rounds 47.6 to 48.8, end 46.63, least 45.07. Level in both.
- `full-board` (five boardings): first 55.51, least 53.88, last 57.13. 5.36 (`board-n1`): 51.26, 50.13, 53.01.

**Why only 1.9 MiB more in `full-loads`:** one loading picture (2.1 MiB in the large buffers, 2 MiB in video memory) was not released after the first arrival. Same dock in 100 runs (`scratchpad/dock.py`): normally 21.2 to 21.9 MiB of large buffers; 23.3 to 24.0 now and then in every version: `helm-535`, `helm-535b` (5.35), `first-1`, `shown-packed` (5.36), `full-loads`. It stays at one picture over 6 and over 20 rounds. No trigger seen (repeated pictures are not it). Follow-up, not for 5.37: find who holds the picture.

### 2026-12-22 18:48 CST: opus-work, Low-memory trial passed: console set-up; split screen

Class: RPCS3, link `full537q`, both mods, exit 0, `DONE`, 0 problems.

- `full-twin` (1080p frame packing, all released switch files, four SPU files, range 2048, 34 steps, 13 pictures right in the one eye RPCS3 shows): free system memory 53.70 / 51.45 / 55.88 MiB (first, least, last); 5.36: `twin-1` 49.20 / 47.26 / 52.32, `twin-2` 50.07 / 47.70 / 51.51. Left-eye copies 1,037 compared, right-eye 879, none different; no SPU job failed.
- `split-q1` (720p over-under, joined by hand from Mod Config, 28 steps, 14 pictures): 54.32 MiB least (`split-7`: 50.70), 2,722 copies compared, none different. Player 2 left the loaded area when the two walked apart and was put back (the split-screen code's own rule).
- The low-memory trial is passed: the savings go into the package (`full537q`).
- The emulator's options and pad profile are the originals (checked while it was closed). The empty `saves/Player_2` folder of `split-8` was moved to `run/out/split-8/left/Player_2-empty`.
- Queue: a pause was inserted after line 53, so the numbers in `queue.log` are one higher from `switched-1` on.

### 2026-12-22 18:59 CST: opus-work, 5.37 package built; switch files checked; displays running

- **Package** `outputs/OpenMW-5.37/Morrowind-HD-PS3-05.37-Companions-Vivec.pkg`, 777,068,128 bytes, sha256 `ac2e20287569fe936559c34c9d49eacfb873c9a7587289f959451fd4c0a5367a`, link `full537q` (EBOOT `592fd650cb2a0950…`). 1,217 files; against 5.36: one new script (`ps3buttons.lua`), 17 changed scripts, `PARAM.SFO`, `EBOOT.BIN`, `eh-tables.bin`. The 18 scripts equal the tested stage `stage-t10`, program and tables equal the link. Log `claude/v536/logs/package537.log`. Not finished yet: README, Tests, results, source zip, checksums (`finish537.py full537q`) wait for the display runs.
- `switched-1` (RPCS3, Move + Navigation, all switch files of 5.37 except the pointer's, 34 steps, 0 problems): the wand's Square and Triangle do nothing, T picks up, the companion opens the game's own windows on both sides.
- `padbefore-2` (RPCS3, DualShock 3, `pad-pointer-original`, 16 steps, 0 problems): resting takes no pointer, in the quick keys it is gone after a click. In `padbefore-1` the picture of the resting window was taken after the test had closed it (file time 52:34.5, close 52:33.8; the package build was starting), no fault.
- `full-1080` (short display run, 25 steps, 7 pictures right): 47.51 MiB least, 78 copied draws compared, none different.

### 2026-12-22 19:15 CST: opus-work, 5.37 finished and handed over; display settings checked

- **Handed over:** `outputs/OpenMW-5.37/` with package, `SplitscreenMP.esp`, README, Tests, Test-results.json (53 runs), source archive (782 files), SHA256SUMS. All six checksums right, no private data, 5.36's folder unchanged (its checksums still right).
- **Display settings** (RPCS3, `shownshort`, 25 steps each, 7 pictures each looked at, 0 problems): `full-1080`, `full-ou`, `full-sbs`, `full-sbs720`, `full-packed720`. Both eyes right where the emulator shows both. Least kernel free 47.5 to 51.1 MiB. Copied draws compared 54 to 528, none different.
- **Pointer after a very short push:** in `full-sbs`, `full-sbs720` and `full-packed720` the pointer lay on a row that was not lit. Cause: the D-pad's selection holds until the script sees the pointer come up, one frame later; a push of two or three frames can end before that. `pushes-sbs` (27 steps, 0 problems): after the push no row, after the next nudge row 21 (Quality Restore Agility) lit with its description, Square dropped exactly that item. Cosmetic, in the README's list of known points, no change.
- `soak.py` takes `--resolution` now, for a soak with the console's settings.

### 2026-12-22 19:21 CST: opus-work, owner: cannot drop items?

- **Owner, 19:17** ("Wait wtf i cant even drop items?"), one minute after the hand-over; version not said. Answered: 5.37 = Square on the item; 5.36 has no drop button (pick up with T, point past the edge of the window, T again). Asked which version is on the console, what the bar says beside Square, and whether the logs may be pulled. **No pull before the owner says so.**
- Checked for 5.37: the owner's own button assignment (`move-buttons-nav-a`, pull 20261222-033156Z: Cross and Square exchanged, Triangle and the Navigation's Circle and Cross exchanged) does not reach the windows, the menu reads the wand before the assignment (`Ps3OpenMwInputRuntime.cpp`, `sMenuControls = cameraFrame.controls`). 5.35 and 5.36 start with the same pair (Square = use, R3 = all), so the exchange at the first start fits. `hand-1` (RPCS3): the wand's Square put a cuirass on the ground.
- **Untested point on the console:** if it lists the wand as a pad and SDL has opened it, 5.37 leaves Square, Triangle and Select to SDL. Should the console list the wand but not deliver its buttons that way, Square would do nothing. The last pulls name one controller at the start (SDL gives every pad the same name), so this is open. `openmw-ps3-hardware.log` of 5.37 answers it: `wand_menu_button ... pad=0|1`.

### 2026-12-22 19:42 CST: opus-work, Drop outside the own pack: fault found, fix in test

The owner (19:17): "Wait wtf i cant even drop items?" (version and controller not said).

**Finding (RPCS3, runs `outside-536`, `outside-537`, `outside-t537`, `outside-p537`, `outside-p536`):** in the own pack an item in the hand cannot be put down outside the window: not with the wand (T or Cross) and not with the DualShock 3's pointer (Cross), in 5.36 and in 5.37 alike. It stays in the hand; nothing is lost. At chests and with companions it works (`share-0`). My advice for 5.36 (T, past the window's edge, T) was wrong, and one sentence in 5.37's README says the same. The owner has been told (19:33).

**Cause (read in the scripts, confirmed by the trace `claude/v537/drop/trace.py`):** the own pack opens when the engine says its page is up, a frame after the change of mode (`ps3.lua`, `sync`, since 5.35). `onUiModeChanged` has then already asked which open windows allow an item in the hand, found none, and switched the area outside the windows off (`setWrapperEnabled(false)`); nothing switches it on again.

**5.37's Square** drops the item under the pointer or the D-pad's selection (RPCS3, `hand-1`, `hand-pad`, `pushes-sbs`).

**Fix as a test copy only** (`claude/v537/drop/fix.py`, about ten lines in `ui/windowmanager.lua`, off together with the 5.36 button layout): ask again when a window opens or closes. Tests queued: `outside-f1` (wand), `-f2` (pad), `-f3`/`-g3` (view on the ground: put down, take up again), `-h1`/`-h0` (D-pad selection while the wand points past the edge). Nothing in `outputs/` is touched; a corrected package needs the owner's word.

**More runs on `full537q`, all exit 0, `DONE`, 0 problems:** `full-720` (54.01/50.45/56.51 MiB first/least/last, 22 copies 0 different), `full-ou720b` (54.38/51.57/57.07, 82/0), `full-spu` (62.01/62.01/67.76, 2,738/0; helper processor 186,093 skin calls, 213 compared none different, 188,710 pack jobs none failed), `full-uses` (106 steps, 54.95/51.38/53.63, 346/0). Pictures looked at.

**Order changed:** the two-hour soak (`soak-long`) starts right after the drop tests; `hand-q1`, `full-helm`, `full-browse` wait in `queue-later.txt`.

### 2026-12-22 19:47 CST: opus-work, Drop fix works with both controllers; 5.38 prepared, not built

**The fix works in RPCS3 for both controllers** (test copies on link `full537q`, mods 5.37 plus `claude/v537/drop/fix.py`; exit 0, `DONE`, 0 problems):

| Run | Controller | Result |
|---|---|---|
| `outside-f1` | Move + Navigation (fake wand) | T outside the window: chitin cuirass on the ground; Cross outside: a spear on the ground; carried icon visible at the pointer, weight 180.20 to 149.20 |
| `outside-f2` | DualShock 3 | Cross outside, twice after opening the pack anew: common pants and fur helm on the ground |

The fix also keeps the D-pad's selection while the wand moves outside the windows (as it was while the area was off).

**Prepared, nothing built:** `claude/v538/mods/make538.py` (5.37's payload, `ui/windowmanager.lua` and `ui/draganddrop.lua` corrected, plus the READY record; `--test` passes), `claude/v538/release/{package538,finish538}.py`, draft text. Same EBOOT as 5.37 (`full537q`). A 5.38 package needs the owner's word (their order: stop after 5.37); the question is put to them at 19:50.

**Queue:** `outside-f3`/`-g3` (take an item up from the ground again, with and without the fix), `-h1`/`-h0` (D-pad selection and frame times with the wand pointing outside), `drop538-1..3` (the exact 5.38 scripts: the owner's controllers through all windows, DualShock 3 in the own pack, ground), then the two-hour soak `soak-long` (task `bm7g1kgm0`), then `queue-later.txt`.

### 2026-12-22 20:01 CST: opus-work, Area outside the windows: D-pad selection, frame time, second form of the fix

**More about the area outside the windows** (RPCS3, link `full537q`, fake wand; every run exit 0, `DONE`, 0 problems)

- `outside-h0` (5.37 as delivered): own pack open, the wand points outside the window, the Navigation's D-pad has selected an item: **Cross and T do nothing.** Same cause as the missing drop.
- `outside-h1` (first fix): both react, but Cross **picks the item up instead of using it.** The engine marks a click as Cross when the button comes up (`InventoryClickScope` around `injectMouseRelease`), the area asked when it went down. By the code the delivered 5.37 does the same at chests and with companions; `outside-h3` is to show it.
- Frame time in the paused pack, 6 s each: pointer in the window 21.02 / 21.11 ms (fix / delivered), pointer outside 24.50 / 20.95 ms: the area costs **3.5 ms a frame**, because the wand moves the pointer in every frame and each move cast a ray through the world. The game's own windows cast the same kind of ray in every frame.
- `outside-f3`, `-g3` looked at the sky and `-f4`, `-g4` at the water (nothing can be put down there): they show the drop at the feet once more, nothing about taking things up from the ground.

**Second form of the fix** (`claude/v537/drop/fix.py`, `make538.py --test` passes, only `windowmanager.lua` and `draganddrop.lua` change): the D-pad's selection is served when the button comes up; with a wand the area looks at the world at most eight times a second and not at all while the D-pad has the selection; nothing is redrawn that did not change. Queued: `outside-h2`, `-f5` (this form), `-h3` (delivered), then `drop538-1..4` with the exact files, then the soak (about 20:25 to 22:40).

### 2026-12-22 20:13 CST: opus-work, Drop fix, second form: tested; the D-pad fault at chests

**The second form of the fix works; the D-pad fault is in the delivered 5.37 at chests too** (RPCS3, link `full537q`, fake wand + Navigation; exit 0, `DONE`, 0 problems, pictures looked at)

| Run | Scripts | Result |
|---|---|---|
| `outside-h2` | 5.37 + second form | wand outside the window, item selected with the D-pad. Own pack: Cross uses it (the worn trousers come off), T picks it up, Circle puts it back, Square drops the next one. Chest: Cross takes the longsword (weight 179.20 to 199.20), T picks the helmet up, T outside drops it at the feet |
| `outside-h3` | 5.37 as delivered | own pack: Cross and T do nothing, Circle closes the pack. **Chest: Cross picks the longsword up instead of taking it** |
| `outside-f5` | 5.37 + second form | view on the ground: T puts the cuirass down where the wand points (128 units away), its tooltip shows there, T takes it up again, T in the window puts it back, Cross puts the spear down |

Frame time in the paused pack, pointer in the window / outside it (6 s each, the runs differ by up to 4 ms among themselves, so only the difference within a run counts): delivered 21.11 / 20.95 ms, first form 21.02 / 24.50 ms, second form 22.73 / 21.45 ms. Looks at the world: 36 in 5 s with the second form, 129 to 152 in 5 s in the delivered 5.37 at a chest. The 3.5 ms are gone, and chests get cheaper as well.

Still running: `drop538-1..4` (the exact files `make538.py` writes, without the trace). No package beyond 5.37 was built. `soak.py` was read and dry-checked before its first start: its launcher applies, all 15 kinds of steps exist, 40 loops are 1,806 steps with 5,488 s of waits.

### 2026-12-22 20:24 CST: opus-work, Owner's yes to 5.38; final files tested, package building

**The owner said "Yes" to 5.38 about 20:15.** Scope: 5.37 plus the drop fix (second form), nothing else.

- Dry run of `package538.py`: exit 0, exactly three mod files differ from 5.37 (`draganddrop.lua`, `windowmanager.lua`, `READY`). The real build started 20:23, log `claude/v536/logs/package538.log`.
- Runs with the exact files (`--mods 538`, link `full537q`; exit 0, `DONE`, 0 problems, pictures looked at): `drop538-1` (wand, own pack and chest, 106 steps): every written-down state equals `hand-pad` (5.37); `drop538-2` (DualShock 3, own pack, 85 steps): right; differs from `btn-pack1` only where that older script version did not show a put-back item in the list again, and by the random strength of one eaten ingredient; `drop538-3` (wand, open ground, 41 steps): put down where it points, taken up again, put back.
- Still in the queue: `drop538-4` (DualShock 3, hidden pointer outside), `-5` (DualShock 3, open ground, a favourite must not go), `-6` ("PS3 button layout" on, off, on).
- Read, not played: taking somebody's thing off the ground with the own pack open goes through `moveInto` (global.lua), `isStealing` and `commitCrime`, as with a chest open.
- The soak will use 5.38's files (`claude/v536/run/soak538.sh soak-long`), after the hand-over. The waiter for the soak on 5.37's files was stopped before it had started anything.

### 2026-12-22 20:35 CST: opus-work, 5.38 handed over; the two-hour soak runs with its files

**5.38 "Drop Items" handed over 20:35** (owner's yes about 20:15): `outputs/OpenMW-5.38/Morrowind-HD-PS3-05.38-Drop-Items.pkg`, 777,069,536 bytes, sha256 `ff5ddc7dca629f5dd3432fa42c08921ed331d7095f0cee64917bceb22c7c6f0b`, 1,217 files, receipt `openmw-ps3/artifacts/diagnostics/v538-package-full537q/result.json`. Against 5.37 four files differ: PARAM.SFO, `draganddrop.lua`, `windowmanager.lua`, `READY`; EBOOT and unwind tables are the same files. README, Tests.md, Test-results.json, source zip and SHA256SUMS checked.

Class of all evidence: RPCS3 and file comparison. **No console run.**

- `drop538-4` (DualShock 3, 44 steps): the hidden pointer lies outside, the D-pad's selection counts; map page and back; Cross outside with an empty hand does nothing.
- `drop538-5` (DualShock 3, 60 steps): put down where the pointer is; the test then pushed the pointer 13 pixels off the item, so its other steps say nothing. `drop538-7` (61 steps, smaller push): put down, taken up, put back, a second item, a favourite refused with the message and put back.
- `drop538-6` (DualShock 3, 55 steps): "PS3 button layout" on: drops; off: stays in the hand as in 5.36; on again: drops.
- All seven runs used the 104 inventory scripts of the package, byte for byte.
- Cosmetic, seen again, not changed: the description shown outside the windows is one pointer movement old (chests in 5.37 as well).

Soak `soak-long` with 5.38's files started 20:36 (`claude/v536/run/soak538.sh soak-long 40 2.2`, log `claude/v536/logs/run-soak-long.log`), expected end about 22:50.

### 2026-12-22 20:49 CST: opus-work, Soak: the first four rounds

`soak-long` (5.38's files, link `full537q`, 1080p frame packing with the console's settings) runs as planned: started 20:35, about 2:50 per round, 40 rounds until about 22:35. After four rounds: 0 problem lines, no `FAIL`. Kernel free at the dock after each round: 54.07 (start), 42.51, 42.95, 42.45, 41.88 MiB, least 40.82. The drop after the first round is the towns' and halls' content kept in the arena; whether anything keeps falling is for the later rounds to show. Live view: `python -B claude/v536/run/soaklive.py soak-long`.

`queue-later.txt` now has `full-helm` and `full-browse` with 5.38's files; `hand-q1` is covered by `drop538-1`.

### 2026-12-22 21:05 CST: opus-work, Soak: rounds 1 to 9, the skeleton lines explained

Class: RPCS3, `soak-long` (5.38's files, link `full537q`, console settings), still running.

- **"RigGeometry rendering with no skeleton"**: 55 lines in five groups of 8 to 15, first at 02:49:34 of the emulator's clock (round 5). In 232 earlier logs of mine the line never appears. Every group is the first frame after an arrival in a town, and all of them come after 20:00 of the game's clock (start 15:38, about 1.1 h per round). My earlier runs were all by day. Read in the code: at night `updateEquippedLight` gives people torches once a second, which rebuilds all their body parts; a skeleton that was updated once and is not in view skips its update, so the new parts look for their skeleton only when they are drawn. The code does that in the same frame. Inferred, not yet shown: `night-q1` (5.38) and `night-o1` (5.35) in `queue-later.txt` arrive in four towns by day and at night and print who holds a torch.
- **`rsx_heap_fail`** (7): startup's search for the largest block, the same in every earlier run.
- **Memory**: used after each load has cleared the world: 40.40, 42.14, 42.54, 42.74, 42.64, 43.00, 43.69, 44.25, 43.93 MiB (`soakrounds.py`). The towns repeat after 17 rounds, so rounds 18 to 40 against 1 to 23 decide whether something leaks. Kernel free at the dock after round 9: 37.07 MiB, least 33.45.
- Frame rate at the dock: 10 to 13 by day, 7 in rounds 7 to 9 (23:30 to 01:47 of the game's clock). To be compared with the next day's rounds.

New tools: `soaklive.py`, `soakrounds.py`, `soakarrive.py` (all also work while the soak runs); probe steps `hour`, `torches`; plan `nighttowns`.

### 2026-12-22 21:24 CST: opus-work, Soak: what eats the memory

**The memory that long play eats: NPC Schedule keeps whole cells loaded.** Evidence by class:

- **RPCS3, `soak-long`:** cells that cannot be parked because of `lua_custom` rise from 3 (576 objects) in round 2 to 24 (5,856 objects) in round 12 and stay there (`OPENMW_PS3_CELL_RESIDENT`). The heap's 512-byte class (objects and carried items) grows from 3.46 to 9.77 MiB between 02:51 and 03:09, used memory at the dock from 74 to 83..85 MiB, the arena from 83 to 95..100 MiB. Kernel free at the dock: 42.5 (round 1), 31.8 (12), 30.9 (13), 26.6 (14), 33.0 (15).
- **Physical PS3, pulls 20261222-003500Z and 20261222-033220Z** (`openmw-claude-sweep.txt`): 26 to 28 cells with 5,903 to 6,412 objects of 11,143 to 12,642 loaded are `lua_custom`, right from the start of the session; 8 to 13 more cells (1,651 to 2,936) are held as `moved`. This is the "console heap gap" of the note on 5.10 (512-byte class 12.6 MiB on the console against 6.4 to 7.1 in the emulator), never reproduced until today because no earlier run spent nights in many towns.
- **Read in the code:** `npcschedule_global.lua:391` adds `npcschedule_npc.lua` to people; no line of the mod ever removes it, and the save keeps it. Cell parking v6 refuses a cell with such a script (known since 2026-12-07 as "NPC Schedule city cells", never followed up).
- Not a leak of the program: memory left after each load has cleared the world stays between 42.5 and 45 MiB from round 3 to 14. `parked_state_bytes` (15.4 MB) is a counter that a load does not reset.

Possible remedy (not built, needs the owner's word because it is beyond 5.38): the mod takes its script off people without any state of their own once the player has left them.

### 2026-12-22 21:26 CST: opus-work, Soak: 20 of 23 stuck cells hold nothing

Read further into it while the soak runs:

- **What the parking code does** (`claude/v510/park/cellstore_park.v510e.inc:297`): it refuses a cell as soon as one object carries a script that only a global script attaches, whether or not that script has saved anything (the `LUAS` entry comes before any `LUAD`, so the count `lua_custom` includes both).
- **What the cells really hold** (`savecells.py` on the test save of round 16, 297 cells): 23 cells carry `npcschedule_npc.lua` (75 people); only 3 people in 3 cells have data of that script. So 20 of 23 cells could be parked if the entry stayed in the parked state as it stays in a save; the script would be attached again when the cell comes back, which is what already happens after every load.
- **Where the size comes from**: used memory at the dock 73.7 to 76.6 MiB with about 3 such cells (rounds 2 to 6), 81.1 to 85.1 with 24 (rounds 12 to 16): about 8 MiB for 21 cells with 5,280 objects. Estimate, places and hours differ; `release-q1` (last in `queue-later.txt`) measures it in one session: ten towns at night, memory, script taken off, memory.
- Copies of the test save of every round from 21:25 on: `claude/v536/run/out/soak-saves/`. Script data of the global scripts in the save: 7.8 KB, no growth there.

A fix would be about ten lines in the cell store unit and a new link, so it is beyond 5.38: **asked the owner**.

### 2026-12-22 21:28 CST: opus-work, Owner: yes to 5.39 (stuck cells)

**The owner answered "Yes"** (about 21:30) to: "Should I build 5.39, which is 5.38 plus this memory fix, once the soak is done?" So 5.39 = 5.38 plus: a cell whose people carry a script attached by a global script, but without data of that script, may be parked, with the script's entry kept in the parked state. Behind a switch file. Nothing else goes in; after 5.39 stop again.

### 2026-12-22 21:37 CST: opus-work, 5.39: the fix is written, compiled and checked on real saves (host)

- Unit `claude-cell-parking-v539-a` (member 255, `cellstore.cpp`), builder `claude/v539/park/build255.py`. The recipe first reproduces 5.38's member `8f6cf957…` exactly; the new object is `0df29df6…`; the header is unchanged.
- What changes: NPC Schedule's script (`scripts/npcschedule_npc.lua`, found by its path) **without data of its own** no longer keeps a cell loaded; its entry is dropped from the parked state like those of the built-in actor scripts, and the mod attaches it again when it needs somebody (`ensureScript` before every order). With data (somebody walks home, is at home, comes back) the cell stays loaded as before; the same if somebody who carries it is hidden without data. Scripts of other mods: as before.
- Decided against keeping the entry in the parked state: script numbers are translated through the loaded save's list when they are read (`ScriptsConfiguration::mapId`), which is right only for numbers from that save.
- Switch file `USRDIR/config/park-schedule-off`: as 5.38. Census: `OPENMW_PS3_CELL_PARK_LUA … schedule=<id>` once, `schedule=<cells>/<people>` in `OPENMW_PS3_CELL_RESIDENT`.
- Host fixture (`claude/v539/park/hosttest/make.py`, log `claude/v536/logs/park255-host.log`; both functions cut from their real sources, address and UB sanitizers): four saves of the soak, 297 cells each: refused 23 -> 3 cells, 20 let go (64 people), every other byte of the state unchanged; with the switch file identical to 5.38; 9 made-up edge cases right. PASSED.
- Not built yet: the link (after the soak, the PC's memory would not carry both).

### 2026-12-22 21:48 CST: opus-work, 5.39: points from the mapping session checked, night tests added

- The mapping session wrote about the history of parking v6 and about people the mod still handles (information, no order). Checked in the code and in saves:
  - The mod forgets a person whose object is not valid (`npcschedule_global.lua` 419, 627, 1127, 1175). The local script's `onSave` writes data whenever `state`, `savedWander` or `walkOutWaiting` is set, and every phase the global keeps (`delaying`, `walking`, `disabled`, `inside`, `returning`, `walkingOut`) sets the local `state`. Read in the code: whoever is handled has data, so their area stays loaded.
  - New tool `claude/v536/run/savefolk.py FILE` decodes both sides out of a save and lists everybody handled WITHOUT own data. The eight copies of the soak's save are daytime saves: 0 handled, 75 carry the script, 3 with data (only a kept wander package, left by the mod when no shelter was free). They prove nothing for the night; `clock-on`/`clock-off` leave a night save.
  - **The owner's console lets night follow the PS3's clock** (physical PS3, `openmw-wp1159.log` of four pulls: `hour source=ps3-clock hour=18.73 … 22.39 game_hour=13.67`). The people test now covers it: `go.py --sky HH:MM:SS` (marker `use-ps3-clock-for-game-time` and RPCS3's clock offset), plans `clocknight` (23:00 passes in Balmora, two inns, Ald'ruhn; away 90 s, save, load, back at night, away again, a save that stays) and `clockmorning` (that save, started again before 6:00).
  - A script-only fix would keep 5.38's program, but it would not free what a save brings along: scripts of people in loaded, inactive cells do not run, and the console starts with 26 to 28 such cells. So the change stays in the program, as the owner was told, with its switch file.
- `queue539.txt` now: `stuck-on/off`, `clock-on` + `dawn-on`, `clock-off` + `dawn-off`, `folk-on` (game calendar, save and load at night while away), `twin539`, `loads539`, `pack539`, `hand539`, `boarding539`, five display settings, `folk-off`, `split539`, `vivec539`.

### 2026-12-22 22:03 CST: opus-work, 5.39: the fix covers three helper scripts, not one; tests now run the released mods

- **Gap found in my own check.** My host test counted only NPC Schedule's script as "attached by a global script". The game counts every CUSTOM-only script. With the real script lists the soak's saves have 25 refused cells, not 23: 19 + 3 with data by NPC Schedule, 2 only by the boats' `follower.lua`, 1 (the dock) by `follower.lua` + `ripple-source.lua` + NPC Schedule's.
- **The console may be stuck on another script.** The census of all pulls since 20 December names the cave Zainsipilu (332 references) as `lua_custom` in nearly every session. NPC Schedule cannot reach a cave (`isInCity`, whitelist on in all pulled option files). At that time (5.12 to 5.28) only three CUSTOM scripts existed: `console/local.lua`, `ps3aura/actor_hit.lua`, `npcschedule_npc.lua` (`openmw-wp1159.log`). So it is most likely AURA's hit script, attached to everybody near the player while a taunt option is on. Both taunt options are off in all eleven config pulls (9 to 20 December), so it would be a leftover in the save (inferred, not proven: no console save newer than 7 December is on this PC).
- **Unit `claude-cell-parking-v539-b`** (member 255, object `d4555b5d…`; -a was never linked): `npcschedule_npc.lua`, `watercraft/follower.lua` and `ps3aura/actor_hit.lua` without data no longer keep a cell. All three do nothing without data; the boats attach theirs again (`follower-scan.lua`), NPC Schedule as well (`ensureScript`). AURA did not, for people it already knew: one condition changed in `ps3aura/global.lua` (`claude/v539/release/stage`), only effective with taunts on. Same switch file `park-schedule-off`. The census now says what still holds cells: `helpers=<cells>/<scripts dropped>` and `held=<script id>[d]:<cells>` (d = it holds data), so the next console pull answers the question above.
- Host test with the real lists (`claude/v536/logs/park255-host-b.log`): PASSED. Four soak saves 25 -> 4 refused (3 with data, 1 with the boats' ripple source), the two console saves of 7 December 7 -> 1; every other byte the same; with the switch file as 5.38; twelve made-up cases right.
- **The emulator's copies of NPC Schedule and AURA are older than the released ones** (NPC Schedule from before "Errands", AURA not even registered). `go.py --released` puts the released files in for one run and back afterwards (originals in `claude/v536/run/emulator-mods/`, checked before and after each run); `--taunts` also switches AURA's taunts on. The people, memory, loading and boarding runs of 5.39 use it. New plan `taunted`.
- `package539.py` and `finish539.py` know the one changed script.

### 2026-12-22 23:36 CST: opus-work, Soak finished, link 5.39 repeated, the curse, PlayStation Real

**Soak of 5.38, `soak-long`** (RPCS3, link full537q, 1080p frame packing, the console's settings, 20:35 to 22:42): 40 rounds, 130 minutes,
`DONE`, no `FAIL`, exit 0. Evaluation `logs/soak-long-eval.txt`.

| | start | rounds 1-6 | round 14 | rounds 15-27 | rounds 28-40 | end |
| --- | --- | --- | --- | --- | --- | --- |
| kernel free at the dock, MiB | 54.1 | 42.5 to 39.7 | 26.6 | 30.1 to 33.0 | 25.3 to 31.9 | 32.1 |

Least value of the whole run 24.8. In the second half the free memory falls by 0.09 MiB a round, the scripts grow by 0.03 MiB. What stays in
memory when a save is loaded is level from round 14 on (44.0 to 45.3 MiB): the program itself loses nothing. The fall at the beginning is the
areas that may not be put away (3 cells in round 2, 24 from round 12 on), which 5.39 corrects. 876,542 meshes packed, 1,852,019 skins and
16.5 million packets on the SPU helper, no mismatch, no failure.

**Link.** `full539p` linked at 22:50. `full539q` stopped at 22:52: `compact.py` found an unknown number that looks like an address of the function
table. It is `03330100` in `SlabDetail::Classes`, the allocator's table of block sizes (reciprocal and count), and only its neighbour made it look new:
the table now begins at 0x30d0000. `claude/v539/opd` is a copy of `claude/v537/opd` that knows this table. Linked again 23:22-23:24: EBOOT
`5200c38ff1e5cf56...`, 16,501,280 bytes, proven against `full539p`. The stopped try lies in `...-full539q-stopped2252`. The chain script had
reported 0 for the failed link, so half an hour was lost.

**The bodyguard: a strength curse, tried in the emulator** (`cursed539`, link full539q). After "Dread Curse: Strength" 20 times: strength 0 of 100,
capacity 0, the share window says "71/0", the stats window "Strength: 0"; the player goes 620 units away and the guard stays. So points 1 and 3 of the
owner's report have one cause, and it is a rule of the game, not a fault of the port.
**My advice from 22:32 was wrong:** a potion used in the companion's pack (R3) is drunk by the player (`IER_UseItem`, `actor = omwself`). Two potions
were gone and the guard's strength stayed 0. Told the owner at once (23:32). By the engine's code a companion never drinks strength potions in a fight
either (`spellpriority.cpp`, RestoreAttribute returns 0). A change that lets companions drink out of their own pack is written but NOT part of
5.39: `claude/v539/drink/drink.py`; runs `cured539`, `drink539`, `drinkhand539` are in the queue. The owner decides.

**PlayStation Real, people table: one character at a time** (owner's answer "Yes, one at a time"). Changed: `world_panel.py`, `full_access.py`,
`resident_inventory.py`, `app.py` (title 5.39) and `tests/test_full_access.py` in `openmw-ps3/tools/playstation_real`; originals in
`claude/v539/before/playstation_real`, change script `claude/v539/companion/one_character.py`, build in `claude/v539/companion`. 185 tests pass (host).
On a copy of the owner's data: 3,442 and 3,441 people, nobody twice. The finished exe starts and closes on test data. Delivered 23:34:
`outputs/PlayStation Real 5.39/`. Not tried together with a PS3.

### 2026-12-22 23:46 CST: opus-work, Owner's yes: companions drink out of their own pack (in 5.39)

The owner's answer to "Should companions drink the potions you use in their pack, in 5.39?": **"Yes, add it"** (about 23:42). So 5.39 = 5.38 + the memory
fix + `claude/v539/drink`. Package with `package539.py full539q claude/v539/links/run_full_539.sh --drink` (stage `claude/v539/mods/make539.py`: four
files of the inventory and their stamp differ from 5.38).

`cured539` (RPCS3, link full539q, the scripts of 5.38): player 15 of 40 strength, guard 0 of 100. R3 on the potion in his pack: the player has 35, the
guard still 0. When the guard himself drinks (`UseItem` with him as actor): 20, then 40 of 100, capacity 100, then 200, and he comes from 492 to 270
units. So the engine cures him at once; only the window gave the potion to the wrong one.

### 2026-12-22 23:55 CST: opus-work, Cross takes the open scroll or book; the potion change is tested

The owner (23:47): "please make sure that cross picks up an item when it says so. eg: picking up a scroll first displays it but i have to manually move the
cursor to "Take" to actually do so". It goes into 5.39.

Cause (code): the bar at the bottom of a scroll or a book says "Take" beside Cross, and `ScrollWindow/BookWindow::onControllerButtonEvent` do take on A. But with
a Move wand every Cross is injected as a mouse click at the pointer (`inputmanagerimp.cpp`), the Navigation's Cross too (`gamepadToGuiControl`, `treatAsMouse`),
and so was a DualShock 3's while its pointer can be seen. All other windows that show "Take" (the old container and companion windows, the new ones) take
what the pointer is on.

Change: `claude/v539/take/edits.py`, units `claude-pad-pointer-v539-a` (member 42, `crossTakes()`) and `claude-wand-manager-v539-a` (member 44). In the modes Scroll
and Book, when "Take" is shown and no question is open, Cross goes to the window. On an ImageButton, Button or ScrollBar it goes on clicking; T and the Move button always click.
Switch file `config/reading-cross-original`. New link `take539q` (plain twin `take539p`), script `claude/v539/links/run_take.sh`; from `stuck-off` on the queue
runs on it with `--mods 539` (5.39's own scripts, `claude/v539/mods/make539.py`). Test plans `readhand`, `readpad`.

Potion change, final files: `drink539` (DualShock 3, R3): potions 6 → 4, food 3 → 2, guard 0 → 40 of 100 strength, capacity 200, follows (226 units after a move);
the shirt went to the player; the player's own strength stayed at 15 of 40. `drinkhand539` (wand, Square): one potion, one food, 20 of 100, capacity 100, follows (220);
Square on the shirt and on the bottles picks up, T on the potion asks how many to pick up. Both DONE, no problem lines. `ru.yaml` has the three texts too.

### 2026-12-23 00:01 CST: opus-work, Memory fix measured: 5 to 7 MiB more kernel memory

Memory fix on and off, one link (`full539q`), one save from the soak's 18th round (RPCS3, `pair.py stuck-on stuck-off`), kernel free in MiB:
loaded 45.01 / 40.13, settled 47.70 / 42.01, after three towns 45.63 / 38.82, after another save and load 50.45 / 45.26, least 42.26 / 35.82: **+4.9 to +6.8 MiB**;
heap in use 5.6 to 6.3 MiB lower. Settled: 15 areas with 2,791 objects against 33 with 7,334. Held for good: 3 (759 objects, NPC Schedule's own data, `held=43d:3`)
against 21 (5,302, `held=43:21`). Both runs DONE, no problems.

Correction to the entry about the soak: 49 of its 909,360 replay batches were not taken by the SPU helper (`batches_failed=49`); nothing mismatched, no job failed.

### 2026-12-23 00:29 CST: opus-work, Cross takes scrolls and books; first night on the console's clock is right

Class: RPCS3, link `take539q` (EBOOT `4882e243…`), files of 5.39.

**Cross in scrolls and books** (`readhand539`, `readpad539`, both DONE, 0 problems, 2 known refused draws): wand Cross takes the scroll and the book with the
pointer in the middle of the page, the Navigation's Cross too, the DualShock 3's Cross with and without a visible pointer. T does nothing there, Circle closes and leaves
the item, Cross on a scroll of one's own does nothing. With the DualShock 3's pointer on "Next" (steered by `claude/v539/take/arrow.sh`) Cross turns the page and does not take the book.

**Night on the console's clock** (`clock-on`, then its night save in `dawn-on`; released NPC Schedule and AURA): 21 people handled at 23:00 (18 at home, 2 in an inn, 1 on the way);
`savefolk.py -v` on the night save: 21 of 21 hold own data, **handled WITHOUT own data: 0**. Places with such data stay loaded (4 of them, 754 objects), all others leave memory.
After 6:00 all 21 were sent back (19 "Morning" lines and the two from the inn), 8 had arrived when the run ended. One person missing from the list "morning-balmora"
was being moved at that very moment ("Returned" 0.2 s later). `npclog.py` had read nothing since it was written (wrong folder): repaired.
"RigGeometry rendering with no skeleton" (16 and 34 lines, one frame each after a jump) also stands 397 times in 5.38's two-hour run: not new.

### 2026-12-23 00:45 CST: opus-work, Another project's emulator holds the PC; two-night test good

At 00:28:36 another project of the owner started its own emulator on this PC (`H:\MarioKartWiiS3\work\rpcs3\rpcs3.exe --headless`, a crash check for up to
120 minutes, below normal priority, no picture; it listens to XInput pad 2). `folk-on` ran beside it to its end (DONE, 50 steps). The next four runs
(taunts539, twin539, loads539, hand539) stopped at once at my own check "no rpcs3.exe on this PC": nothing had run, nothing was left behind.
`go.py` now waits until no emulator runs instead of failing, and the four stand in the list again (lines 19 to 32 are needed before the hand-over).
A mode in which both run beside each other is prepared and off: the file `claude/v536/run/beside-others` switches it on (own emulators are still refused, a
neutral spare pad takes number 2). **Only on the owner's word**; asked at 00:47. Without an answer the list goes on by itself when the other emulator has ended.

Two nights with the game's clock (`folk-on`, RPCS3): Balmora, Ald-ruhn, Gnaar Mok. 37 people sent home, 37 sent back, after both nights everybody stands
outside again (16, 24 and 6 people, as on the first day). `npclog.py` counts.

### 2026-12-23 00:46 CST: opus-work, The PC is free again, tests go on

The other project's emulator ended by itself at about 00:46:25. The list goes on with `taunts539`; the mode "beside each other" was never used and stays off.
Correction to the entry before: after the second night only Ald-ruhn was listed again (24 of 26 as on the first day); Balmora and Gnaar Mok were listed after the first night.

### 2026-12-23 00:48 CST: opus-work, The other project's emulator is back; my starts wait and try again

The other project starts one emulator run after the other: the next one began at 00:46:36, about ten seconds after the last had ended, and my `taunts539` lost the race
(stopped by the launcher's own check, nothing ran; put aside in `claude/v536/run/out/unstarted/`). `go.py` now waits and tries again when it was not started, and
`shots.py` waits with it. The list goes on by itself: lines 21 to 34 are needed before the hand-over. The question to the owner (beside each other, or wait) is open.

### 2026-12-23 00:56 CST: opus-work, 5.39 package built (not handed over)

`outputs/OpenMW-5.39/Morrowind-HD-PS3-05.39-Memory-Fix.pkg`, 777,075,216 bytes, sha256 `6bfe1026a66c711bb9bf1896756c292beb26b5dd95a32ff306d8c64dd63f26fe`, 1,217 files,
link `take539q` (EBOOT `4882e243…`), receipt `DIAG/v539-package-take539q/result.json`, log `claude/v536/logs/package539.log`. **Built, not handed over:** the tests of the
final program (queue539.txt lines 21 to 34) have to pass first. Still to make: `runs.json`, `Tests.md`, `finish539.py take539q` (README, Tests, results, sources, checksums).

### 2026-12-23 01:02 CST: opus-work, Tests start in the gaps of the other project

`go.py` now makes a run fully ready and waits **right before the start** until no emulator runs on this PC (looks every 0.3 s), so a test of ours starts in the seconds between two runs
of the other project. It never starts beside a running one; the other project may start its next run beside ours, as it did at 00:28. `claude/v536/run/mine.py` tells
our emulator from others by its folder (pictures and checks use it), `padfeed.py` always puts a pad nobody presses on number 2, because the other emulator listens to it.
Lines 22 to 35 of the list are needed before the hand-over. The question to the owner (both beside each other?) is still open and would only save the waiting time.

### 2026-12-23 01:33 CST: opus-work, Taunt test good; asked what the rule covers

`taunts539` (RPCS3, `take539q`, files of 5.39, AURA's taunts on) got the gap at 01:20:5x: DONE, 0 problems, 4 known refused draws. AURA's script on 10 and 7 people on the first
visit, 17 of them dropped in 4 places while away, on 5 and 8 people on the second visit (Balmora's first figure includes people near the place where the run starts).
The other project's next run began at 01:21:07 beside it. Its runs take 18 to 35 minutes with ten seconds in between, so the gaps give me one test each.
01:34: asked the mapping session, whose brief has the rule "One RPCS3 at a time", whether it covers other projects. The owner has not answered yet.

### 2026-12-23 01:35 CST: opus-work, It stays with waiting; when both emulators ran

Answer of the mapping session (01:35): its rule means our two work lines only, but that is no go-ahead; wait for the owner's word or use the moments when no emulator runs. So it stays.
Windows in which both emulators ran, for the owner to pass on to the other project (`H:\MarioKartWiiS3`), whose run started beside mine each time:
**00:28:36 to 00:41:30** (`folk-on`) and **01:21:07 to 01:26:18** (`taunts539`). From 01:35 on `claude/v536/logs/other-emulator.log` writes the starts and ends of both down.
My package build (WSL) ran 00:45:34 to 00:55:56. Order of the list now: boarding, loads, hand, pack, twin, drinkdpad, readorig, readold, five displays.

### 2026-12-23 01:54 CST: opus-work, Boat and loading tests good, but the boat test was slow

Both on RPCS3, link `take539q`, files of 5.39, `--released`, no other emulator beside them (01:42:09 to 01:45:41, and 01:45:57 to 01:51:22 with the other project's run from 01:50:45 on).
- `boarding539`: DONE 116 steps, 0 problems, 2 known refused draws; boarded and left five times, all views; every "leave" shows the 5 pictures in 5 different places.
- `loads539`: DONE 38 steps, 0 problems, 2 known refused draws; saved in the boat and loaded six times, seated each time. Least kernel memory 49.1 MiB (5.37 in the same test: 46.4).
- **Not explained yet:** `boarding539` ran at 7.2 fps on average, `full-board` (5.37, 22 December 18:36, same plan, without `--released`) at 13.1. lua 2.6 times, drawing 2.2, people 1.8,
  physics 1.5 times as long. No part stands out, and none of 5.39's changes works in every frame, so a busy PC is likely, but it is not shown. New: `claude/v536/run/hostload.py`
  records the PC's load; `boardold539`/`boardnew539` repeat the test with 5.38 and 5.39 under equal settings before anything is handed over.

### 2026-12-23 02:22 CST: opus-work, Wand's inventory test equal to 5.38; first look at the frame rate

- `hand539` (RPCS3, `take539q`, files of 5.39, Move and Navigation; 02:11 to 02:15:38, the other project's run beside it from 02:11:27): DONE 106 steps, 0 problems, 2 known refused draws,
  8 pictures looked at. **All 254 written-down states are equal to 5.38's run `drop538-1`** (`samestates.py`).
- Frame rate, first look with the data at hand (`claude/v536/run/dockrate.py`: frame time on foot at the same dock right after arrival, 100 runs since 22 December 08:00). `full537q` (5.37/5.38)
  62 to 127 ms between 17:20 and 20:31, about 95 on average, so one program alone varies by a factor of two. `full539q` 107 to 133 (23:25 to 23:43), `take539q` 133 to 231 (00:03 to 02:11).
  The slowdown begins with the new link **and** with the time when the other project got busy, so this does not decide it. `boardold539` (5.38) runs since 02:22:30, `boardnew539` follows.
- New tools: `claude/v539/release/fill539.py` (fills the open places of the Tests file from finished runs), `hostload.py`, `watch_others.py`, `dockrate.py`.
- Order of the list now: boardold, boardnew, pack, readorig, drinkdpad, twin; then the five displays; then the rest.

### 2026-12-23 02:24 CST: opus-work, Nothing of 5.39 runs in every frame

- Read in the code: `CellStore::ps3ParkInactiveCells` looks around every 2 s and puts away at most 12 places; 5.39's new check stands only in such an attempt and in the census every 30 s.
  `crossTakes()` runs only when Cross is pressed in a scroll or a book. AURA's new check runs only with a taunt option on. Nothing new runs in every frame.
- The mapping session (02:23, information): a run beside the other emulator says nothing about timing unless both halves of a pair saw the same load; a clean answer is one link with
  `park-schedule-off` on and off. `boardold539` (from 02:22:30) has the other project's run beside it since 02:22:53. If `boardnew539` differs under a similar load
  (`hostload.py boardold539 boardnew539`), the on/off pair on `take539q` comes next; if not, the busy PC is the reason.

### 2026-12-23 02:41 CST: opus-work, The boat test with 5.38 was slow tonight as well

`boardold539` (RPCS3, 5.38's link `full537q` and files, `--released`, 02:22:30 to 02:25:59, PC 21 % busy, the other emulator beside it for about two minutes): DONE 116 steps, 0 problems.
The first 600 slow frames of three runs of the same plan, milliseconds a frame:

| | `full-board` (`full537q`, 22 December 18:33) | `boardold539` (`full537q`, 02:22) | `boarding539` (`take539q`, 01:42, load not recorded) |
|---|---|---|---|
| all | 90.6 | 116.4 | 138.0 |
| drawing / physics / people | 25.2 / 17.8 / 9.1 | 37.8 / 14.6 / 13.5 | 43.4 / 17.4 / 15.9 |
| Lua (Update, LuaStart, lua_sync) | 20.2 | 25.5 | 32.1 |
| places parked / brought back | 182 / 31 | 182 / 31 | 181 / 30 |

One and the same program differs by 28 % between two times of the day, 5.39 by another 19 %, in every part of the frame alike, and the parking did the same amount of work.
Within `boardold539` the five-second means go from 80 to 157 ms with the other emulator's coming and going. This fits a busy PC. `boardnew539` (5.39) still has to confirm it.

### 2026-12-23 02:51 CST: opus-work, Frame rate still open, a second pair comes

`boardnew539` (RPCS3, `take539q`, files of 5.39, `--released`, 02:45:19 to 02:48:43): DONE 116 steps, 0 problems. **The frame rate is still open:**

| Run | Link | ms a frame (first 600 slow frames) | PC, mean over the run | Our emulator / the other / the rest, in threads |
|---|---|---:|---:|---|
| `boardold539`, 02:22 | 5.38 | 116.4 | 21 % busy | 1.02 / 0.11 / 0.52 |
| `boardnew539`, 02:45 | 5.39 | 144.3 | 51 % busy | 1.57 / 1.57 / 0.96 |
| `boarding539`, 01:42 | 5.39 | 138.0 | not recorded | |

- **Correction** to the entry of 02:41: the 80 to 157 ms within `boardold539` did not follow the other emulator. It was there, but used nothing (0.00 to 0.02 threads) during the whole test.
- The pair does not count, the PC was not equally busy. Our emulator also used more processor time a frame with 5.39 (about 0.28 s against 0.11 s), which contention alone hardly explains.
- `boardold2` (5.38) and `boardnew2` (5.39) come behind `pack539`. `claude/v536/run/threads.py` records which threads of our emulator are busy
  (`threads.py boardold2 boardnew2`), `hostload.py` the PC. If 5.39 stays slower under an equal load: `take539q` with and without `park-schedule-off`, then the layout of the two changed members.
- The other project's scripts change only their own process (affinity, thread priorities, timers); it runs below normal priority.

### 2026-12-23 03:21 CST: opus-work, DualShock 3 in the inventory as in 5.38

`pack539` (RPCS3, `take539q`, files of 5.39, DualShock 3; 03:15:48 to 03:19:27, the other project's run beside it from 03:16:40): DONE 85 steps, 0 problems, 2 known refused draws, 14 pictures looked at.
Against 5.38's `drop538-2` 196 of 207 written-down states are equal in every figure. The other eleven differ only in the carried weight after an eaten ingredient (194.08 against 189.60) and in the pointer's
place by 3 pixels. The weight is a roll of the dice: `btn-pack1` (5.37's scripts) had 194.10, `drop538-2` 189.60.
`boardold2` waits since 03:19:30, `boardnew2` behind it. `threads.py` works (pack539: game's main thread 0.73, picture thread 0.43).

### 2026-12-23 04:07 CST: opus-work, The frame rate is clear: 5.39 is as fast as 5.38

**5.39 is not slower.** RPCS3, plan `boarding` (116 steps), equal settings, `--released`; DONE and 0 problems in all four; the PC's load from `hostload.py`:

| Version | Run | PC busy | ms a frame (first 600 frames over 50 ms) | fps, all labels |
|---|---|---:|---:|---:|
| 5.38 (`full537q`) | `boardold539`, 02:22 | 21 % | 116.4 | 9.93 |
| 5.39 (`take539q`) | `boardnew539`, 02:45 | 51 % | 144.3 | 6.87 |
| 5.39 (`take539q`) | `boardnew2`, 04:02 | 68 % | 158.8 | 6.40 |
| 5.38 (`full537q`) | `boardold2`, 03:50 | 84 % | 175.5 | 5.67 |

The four lie on one straight line over the load, whatever the version. `threads.py`: the same threads are busy in `boardold2` and `boardnew2` (main thread 0.54 and 0.49, busiest second thread 0.79 and 0.71).
With that the question of 01:54 is answered; the on/off pair is not needed. Text for the Tests file written (`fill539.py`). Before the hand-over: `readorig539` (waiting since 04:06), `drinkdpad539`, `twin539`.
The five displays, `readold539`, the off nights, split screen, Vivec and trade come after it.
Windows in which both emulators ran, for the other project: 02:11:27 to 02:15:38, 02:22:53 to 02:25:59 (theirs came and went), 02:46:07 to 02:48:43, 03:16:40 to 03:19:27, 03:51:09 to 03:54:41, 04:02:56 to 04:06:10.

### 2026-12-23 05:11 CST: opus-work, Two tests are left before the hand-over

The other project's emulator runs without a break since 04:02:56. New order for the hand-over: `readorig539` and `drinkdpad539` must run first, because two sentences of the README rest on them
(the switch file `reading-cross-original`; Square on a potion selected with the D-pad, and the old layout). `twin539` and the five displays come after it, and the Tests file then says so.

### 2026-12-23 05:21 CST: opus-work, The last two tests before the hand-over

Both on RPCS3, link `take539q`, files of 5.39, no other emulator beside them (the other project's stopped at 05:13:03).
- `readorig539` (switch file `reading-cross-original`, 05:13:03 to 05:16:25): DONE 32 steps, 0 problems. With the switch file Cross leaves the open scroll alone, as in 5.38; T does nothing, Circle closes it
  (`gui=0` 23 ms after the press), the player's own scroll stays open. **The books were not tried:** the scroll stayed open, a `lay` step opens its thing by a simulation timer, which stands still
  while something is open; when Circle closed the scroll, all timers ran out at once and opened the next thing, so the step after Circle saw a window. Not a fault of the game. New plan `readhandshut`
  closes everything before the next `lay`; run `readorig2` (05:20:34).
- `drinkdpad539` (05:16:46 to 05:20:10): DONE 36 steps, 0 problems. Potion selected with the Navigation's D-pad, the wand's pointer elsewhere (639,359): Square gave two potions to the guard (6 to 4,
  strength 0 to 40 of 100, capacity 200), the player's strength stayed at 12 of 40. Square on the shirt picked it up. With the button layout off the window opened; no potion was used there.
  Seen: the description box keeps saying (6) until something else is selected (cosmetic, follow-up). The picture of the old layout came after the window had closed.

### 2026-12-23 05:30 CST: opus-work, 5.39 handed over

**5.39 handed over at 05:31 CST** in `outputs/OpenMW-5.39` (do not change it any more; the next package must be above 05.39):
`Morrowind-HD-PS3-05.39-Memory-Fix.pkg`, 777,075,216 bytes, sha256 `6bfe1026a66c711bb9bf1896756c292beb26b5dd95a32ff306d8c64dd63f26fe`, link `take539q`, EBOOT `4882e243…`; README.md, Tests.md, Test-results.json (25 runs),
source zip (845 files), SHA256SUMS (checked with `sha256sum -c`). Not run on a console.
- `readorig2` (switch file, everything closed before the next thing): DONE 36 steps, 0 problems. Cross and T leave the scroll and both books alone, Circle closes, nothing taken: as in 5.38.
- `twin539` (1080p frame packing, console switches): DONE 34 steps, 0 problems, 89 copied draws compared, none different, least kernel memory 54.0 MiB; the refused draws are the same list as in 5.37's `full-twin`; 13 pictures looked at.
- Report corrected before the hand-over: the right column (not the middle one) of the scroll table is 5.38's way; the DualShock 3's pointer was tried on Next only; trading, split screen and Vivec have not run with 5.39 and now stand under "Not tested".
Next in the list (lines 35 to 40), for things the report calls read but not played: `theft539` (wand), `theftpad539` (DualShock 3), `edges539` (pointer on Close and on the scroll bar, steered by
`claude/v539/take/edges.sh`), `drinkold539` (old button layout; a pack guar as companion), `trade539` against `trade538`. Then the displays, readold539, the three switch-off runs, split539, vivec539.

### 2026-12-23 06:12 CST: opus-work, After the hand-over: theft with Cross, and the long run is ready

- **RPCS3, `theft539`** (wand, link `take539q`, files of 5.39, 05:29:24 to 05:31:32): DONE 17 steps, 0 problems. Cross on a book that belongs to nobody: taken, price on the head 0. Cross on the guard's book
  while he looks on: taken, price 50, the guard starts to talk. So Cross counts as theft, as the README says. The report in the release still lists it as read, not played; the release stays as it is.
- The other project's emulator started at 05:31:25 (7 seconds beside mine) and still runs; `theftpad539` has waited since 05:31:36.
- `claude/v536/run/soak539.sh soak539 20 1.4` waits in the background: 20 rounds (about 65 minutes) with the console's settings, the same as `soak-long` of 5.38. It starts after the test list has ended and
  the other emulator has been off for ten minutes.

### 2026-12-23 06:56 CST: opus-work, Cross on Close, on the scroll bar, and theft with the DualShock 3

Class: RPCS3, link `take539q`, files of 5.39, nobody steering by hand.
- `theftpad539` (DualShock 3 without a pointer, the game's own way since ever): DONE 17 steps, 0 problems, the same as `theft539` with the wand: a book of nobody's 0, the guard's book 50, the guard talks.
- `edges539` (DualShock 3 with its pointer, steered by `claude/v539/take/edges.sh`): DONE 21 steps, 0 problems, six pictures looked at. Cross on Close of a scroll and of a book: closed, not taken.
  Cross on the scroll bar of the longest scroll (`bk_guide_to_vvardenfell`, 13,408 letters): the page scrolls to that place, nothing taken, the window stays open. Cross beside the bar, on the page: taken.
  With the earlier test on Next this covers everything the README says about pointing right at something. The wand takes the same way through the program; its pointer cannot be moved in the emulator.
- Both emulators ran at the same time from 06:53:43 to 06:56:11 (theirs started beside my run).

### 2026-12-23 07:11 CST: opus-work, A pack guar drinks; the old layout has to be tried again

- **RPCS3, `drinkold539`** (link `take539q`, files of 5.39, 07:06:00 to 07:08:52): DONE 31 steps, 0 problems. A creature as companion (pack guar with the same curse): R3 on a potion in its pack, the guar drinks:
  strength 81 to 101, potions 6 to 5, the player's strength unchanged. The first half (old button layout) says nothing: there no row is selected until the D-pad is pressed, so R3 had nothing to use. Plan corrected,
  run `drinkold2` listed behind `trade538`.
- Both emulators at the same time: 06:18:53 to 06:20:34, 06:53:43 to 06:56:11, 07:06:13 to 07:08:52 (theirs started beside mine each time).

### 2026-12-23 07:33 CST: opus-work, Trading with 5.39 is the same as with 5.38

- **RPCS3, trading** (DualShock 3, plan `buttonstrade`, 99 steps, 20 pictures looked at): `trade539` (link `take539q`, files of 5.39) and `trade538` (link `full537q`, files of 5.38), both DONE, 0 problems:
  **245 of 245 written-down states are equal** (merchant, buying, offer, a companion: take, give, carry, a pocket). The accepted offer closes the window, so selling is not in it; `offer539`
  (plan `moveoffer`, wand: selling, an offer the merchant cannot pay, one he refuses, a mercenary's warning) is listed behind `drinkold2` and can be compared with 5.37's `moffer-1`.
- Both emulators at the same time: 07:15:09 to 07:19:08 and 07:29:05 to 07:32:49.

### 2026-12-23 08:13 CST: opus-work, Selling, 1080p and over-under are good; the old layout's Use is on Cross

RPCS3, link `take539q`, files of 5.39. The other project's emulator has been off since 07:54:38, so the list runs on without waiting.
- `offer539` (Move + Navigation: selling, haggling, an offer the merchant cannot pay, one he refuses, a mercenary's warning): DONE 69 steps, 0 problems. **163 of 164 written-down states equal to 5.37's `moffer-1`**;
  the other one is only a line number of the script in the trace output.
- `1080p-539` and `ou-539` (1080p; 1080p 3D over-under): DONE 25 steps each, 0 problems, pictures looked at.
- `drinkold2`: DONE 35 steps, 0 problems, but the test pressed the wrong button. With "PS3 button layout" switched off the scripts exchange two buttons a moment later: R3 is then "take all", which does nothing
  at a companion, Square picks up and **Cross is Use** (`b_SwapUsePickup` is on by default). Not a fault. `drinkold3` presses Cross, R3 and Square in turn.

### 2026-12-23 08:26 CST: opus-work, The display settings are done

RPCS3, link `take539q`, files of 5.39: `sbs-539`, `sbs720-539`, `packed720-539`: DONE 25 steps each, 0 problems, 7 pictures each looked at. With `1080p-539`, `ou-539` and `twin539` every display setting of the console
has now run with 5.39 (720p over-under follows with the split screen).

### 2026-12-23 09:11 CST: opus-work, The old button layout with the DualShock 3

- `drinkold3` (DualShock 3, "PS3 button layout" off, 08:25:57 to 08:29:36): DONE 44 steps, 0 problems. Square on the selected potion asks how many to pick up (as in 5.36), R3 does nothing at a companion (it is "take all").
  Cross clicks where the pointer stands (640,360), not at the row the D-pad selected, so nothing was used. To see who drinks in the old layout: `drinkold4` (plan `drinkoldhand`, the wand's pointer on the potion),
  listed behind `readold539`.
- Both emulators at the same time: 08:26:14 to 08:29:36, and again since 09:09:06 (`readold539` runs since 09:08:53).

### 2026-12-23 09:32 CST: opus-work, The old button layout: the player drinks, as before

- **`drinkold4`** (wand, link `take539q`, files of 5.39, 09:24:48 to 09:27:37): DONE 24 steps, 0 problems. "PS3 button layout" off, pointer on the potion in the guard's pack, Cross: **the player** drinks
  (0 to 20 of 40, the guard stays at 0), as the README says. Layout on again, Square on the same row: **the guard** drinks (0 to 20 of 100, the player stays at 20).
- `readold539` (5.38's own program and files, plan `readhand`): DONE 32 steps, 0 problems; Cross leaves the scroll open, the same as 5.39 with `reading-cross-original` (`readorig539`).
- Both emulators at the same time: 09:09:06 to 09:11:47 and 09:25:11 to 09:27:37. `clock-off` waits since 09:27:40.

### 2026-12-23 10:12 CST: opus-work, The night on the console's clock is the same with and without the memory fix

RPCS3, link `take539q`, files of 5.39, released NPC Schedule and AURA. The same night as `clock-on`/`dawn-on`, this time with `park-schedule-off` (places are held as in 5.38).
- **`clock-off`** (09:38:49 to 09:49:42): DONE 31 steps. Like `clock-on`: 21 people handled at 23:00, 21 of 21 with own data in the night save, 0 without. At home/inn/on the way: 19/2/0 against 18/2/1
  (one person was still walking when `clock-on` saved). Refused draws 7 and 7.
- **`dawn-off`** (09:50:06 to 09:56:54): DONE 19 steps. Like `dawn-on`: 19 "Morning" lines, the same 13 registered again; "Returned" 10 against 8 at the moment the run ended.
- The only problem lines in all four runs are the known "RigGeometry rendering with no skeleton" (16, 16, 34, 8).
- So the memory fix changes nothing in what NPC Schedule does with people at night and in the morning.

### 2026-12-23 10:29 CST: opus-work, A real fault: a script can go on running for an object whose area was put away; one test run crashed

**`folk-off` crashed the game** (RPCS3, link `take539q`, files of 5.39, released NPC Schedule and AURA, switch `park-schedule-off`; start 09:57:21, crash 10:03:40, emulator time 0:06:22; `go.py` still returned 0, the
frozen emulator was ended by the limit at 10:12:23). Run folder `openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/20261223-155709455`, symbols and stack `claude/v536/logs/crash-folk-off/`.

What the logs show
- RPCS3.log: `VM: Access violation executing location 0x39b111e8`, main thread, LR 0x881188 = inside `MWScript::ScriptManager::run`, called from `Engine::executeLocalScripts`. The jump goes through a table over
  the type byte of an object's id; the object had been freed.
- TTY.log, 2 min 9 s before: `Execution of script "WC_Light" failed: moveTo requires an object in this loaded cell...` (16:01:31), directly behind an `OPENMW_PS3_CELL_PARK` line; then `vector::_M_range_check` for the
  same script at 16:01:36, 16:02:14 (twice) and 16:03:39.
- **`folk-on` (5.39 with its default files) has the same first two errors** (06:31:24.877 and 06:31:25.044, directly behind a CELL_PARK line) and then ran ten more minutes without a crash. So 5.39 as delivered has
  the fault; it crashed only in the comparison run.
- Of 276 runs with a log only these two (plan `nightfolk`) have such a line. `soak-long` 0. Console logs pulled 20261220 to 20261222 (up to 5.35) 0.

Cause (read from the code, fits the order of the log lines)
- `teleportNotPlayer` (upstream `mwlua/objectbindings.cpp`, code 0x992d18 in the link, two calls without a condition) puts the script of an object that a mod places into the world's list of running scripts also when the
  area is loaded but not active: for a freshly made object, and for a move within the same cell. The game itself (`World::moveObject`) adds only in active cells.
- Upstream never frees the objects of a cell, so there it is harmless. Our cell parking frees them (`CellStore::ps3Park`) and does not look at that list. From then on the script runs in every frame on freed memory:
  reads, and possibly writes, in memory that belongs to something else by then.
- An entry leaves the list when its area becomes active and inactive again (`clearCell`) or when a save is loaded (`clear`). Saves are not affected: the list is not saved, areas are saved from their own data.

When it happens
1. **Lanterns of the boats, proven by the two runs.** Night falls in the game (after 20:00) while the boat's area is loaded but not active (two or three areas away, or the player is in a building near it), and the
   player then travels more than three areas away without passing the boat. Canoe, dunmer boat, gondola and skiff have lanterns of the mode "night only"; dunmer ship, imperial ship and raft have none. Independent of
   `park-schedule-off`; 5.38, 5.37 and 5.36 have the same code, and so has every version with both the boats and cell parking.
2. **People with a script of their own whom NPC Schedule sends home in the morning: a suspicion, not proven yet.** `snapBackHome` moves them within their own cell. 5 of the 22 people of the test towns have a script
   (llandras belaal, rararyn radarys, balyn omavel, aryni orethi, brallion). Up to 5.38 their areas stayed loaded for ever, 5.39 puts them away, so 5.39 could be worse here. `dawn-on` did exactly this and ended
   without any error line, which proves nothing.

Being checked: `scripts_watch.py` reads the list out of my own emulator's memory during every run (`logs/scripts-watch.log`; active / asleep / DANGLING). `dawn-look` (= `dawn-on`) and `folk-look` (= `folk-on`) stand in
`queue539.txt` behind `split539`.

Not fixed. The fix belongs into a package of its own (above 05.39) and needs the owner's yes: in `ps3Park()`, right before the objects are freed, take the cell's entries out of the list (`LocalScripts::clearCell`, plus
the objects that came back from another cell, by reference), count them in the census line; when the area becomes active again `addCell` adds the scripts anew, which is the game's ordinary rule.
What helps until then, read from the code and not tested: the lanterns of the boats on "Disabled and hidden" (boat menu, Lighting).

### 2026-12-23 10:31 CST: opus-work, Where the lantern fault can happen

- `mooredboats.py` (the mod's own `Watercraft.esp`): four boats are moored in the world, every one with a lantern of the mode "night only": Dagon Fel (7,22), Ebonheart (2,-13), Gnaar Mok (-8,3), Sadrith Mora (17,4).
  The mod keeps a boat in its list once the player has been near it, so the case needs one of these harbours (or a boat the player left somewhere). The plan `nightfolk` visits two of them, which is why only
  `folk-on` and `folk-off` show it.
- The files of 5.35 already have the same lantern code (`claude/v536/work/stage535`), so 5.35 to 5.39 have the fault.
- NPC Schedule in the morning (released file, lines 639 to 690): hidden people are enabled, then placed at the door they left through (`exitAndWalkBack`) when the player is outdoors, or at their old place (`snapBackHome`).
  Both can be moves within the area they already stand in. Whether that leaves scripts behind is what `dawn-look` and `folk-look` have to show.
- Memory note: `ps3-dangling-scripts.md`.

### 2026-12-23 10:32 CST: opus-work, How likely the lantern fault is on the owner's console

- The owner's console has `use-ps3-clock-for-game-time` (config pull 20261221-021908Z): the sky follows the PS3's clock, the game's own hour runs 1:1 and jumps only when time is spent (rest, wait, ship, silt strider).
  The lanterns go by the game's own hour (`core.getGameTime`), so on this console the lantern case needs such a jump over 20:00 near one of the four harbours: a night in an inn close by, or a ship from that harbour
  that arrives after dark (the harbour is then loaded, but no longer active). After that the player has to be more than three areas away for 20 seconds. Rare, but real.
- The people case goes by the PS3's clock (6:00), or by day after loading a save made at night.
- New in the list: `folk-nolua` (= `folk-look` with `park-no-lua`), to see whether that switch keeps both cases away. From the code it should, but it costs much memory in long sessions.
- Waiter for `split539`, `dawn-look`, `folk-look`: task `b7fvp7z3p`. Reader: task `bgb4165dm`.

### 2026-12-23 10:36 CST: opus-work, The owner says yes to 5.40

The owner answered the question "Should I build 5.40, which is 5.39 plus this crash fix, or stay at 5.39?" with **"Build 5.40"**. 5.40 = 5.39 + the fix for scripts of objects whose area was put away. Nothing else goes in.
Work folder: `claude/v540/`.

### 2026-12-23 10:52 CST: opus-work, 5.40: the fix is built and linked

5.40 = 5.39 with one member changed (255, `cellstore.cpp.obj`); nothing else goes in.

**Unit** `claude-cell-parking-v540-a` (builder `claude/v540/park/build255.py`, log `claude/v536/logs/park540-a.log`), object `4d7d1feb…`. The control build reproduces 5.39's member byte for byte (`d4555b5d…`,
`park540-control.log`). The first compile stopped at `localscripts.hpp`: this member's build tree does not have it. It now takes the file of `claude-tree-worldimp`, which is the one the program is built with (it carries the
PS3 additions `retainContainerScripts` …), not upstream's.

**What it does.** In `ps3Park()`, after every reason to refuse and right before the objects are freed: every object of the cell whose script stands in the list is taken out by its address (an object that came back from
another cell can stand there with that cell), the scripts of items in containers and packs with `retainContainerScripts`, then `clearCell(this)`. `addCell` adds them when the area is active again, the game's own rule.
Switch file `park-scripts-kept` = behaviour up to 5.39, for comparisons. Log: `OPENMW_PS3_CELL_PARK_SCRIPT` (the first 100), census line `scripts_dropped=`.

**Links** `script540p` (plain, ELF `6f5c6f52…`) and `script540q` (compact function table, EBOOT `f7aecf22c96d79b6…`, 16,506,048 bytes; 5.39: 16,501,728), logs `link-script540p.log`, `link-script540q.log`.

**Correction to what I told the owner:** the lantern script is byte for byte the same in 5.31, 5.33, 5.35 and 5.39 (`lights.lua` `8b3b99f8…` in the package records). So the fault is in every version with the boats, **5.31 to
5.39**, not only since 5.35. Tell the owner with the hand-over; the README says 5.31.

**Tests lined up** (`queue539.txt`, behind `split539`, which has been waiting for the other project's emulator since 10:12): `lantern540` (new plan `lanterns`: night falls while the player is in the Gateway Inn at Sadrith Mora,
then Balmora until the port is put away, back to the boat, a short trip, away and back again; step `lamps` writes down where each lantern hangs, seen from its boat), `folk540` (the plan that crashed), `dawn540`, `twin540`,
then the counterparts with `park-scripts-kept` (`lanternkept`, `folkkept540`), then `boarding540`, `loads540`, `hand540`, `vivec540`. Reader of the running scripts: `scripts_watch.py`, address of the new link in
`environments.json`. Evaluation: `claude/v540/park/report.py NAME...`.

### 2026-12-23 10:56 CST: opus-work, A second way into the same fault, checked: the fix covers it

The mapping chat pointed out (from memory, 10:55) that `ContainerStore::add` fills the list of running scripts as well, without asking whether the area is active. Checked in the tree: right.

- `ContainerStore::add` (`mwworld/containerstore.cpp:457`), `resolve`, `resolveTemporarily`, `unresolve` (through `addScripts`, 817/839/855) and `unstack` (329) add an item's script in every case. The entry carries the
  container's cell (`unstack`: none) and always the container's store.
- **The fix covers all of them:** `clearCell(this)` by the cell, `retainContainerScripts` by the store of every person, creature and container of the area that has one.
- So the gap is as old as cell parking, not only as old as the boats. How likely is it without the boats? `claude/v540/park/giveaway.py` read the 18,375 dialogue results and scripts of the three content files: 1,505 times
  something is given to somebody by name, and only three of these are items with a script for somebody other than the player: `flora_treestump_unique` (the ring in Seyda Neen, `lookoutScript`), `geilir the mumbling`
  (in his own greeting), `chest_clawfang_unique` (`hunter2Script`). The player is near in all three (read from the files, not played): the stump stands in the area beside the lookout's, whose script needs the player within 512 units; Geilir gets it in his own dwelling; the chest stands in the tomb of the hunters whose script it is. Everything else that adds scripts in the engine
  (`initObjectInCell`, `moveObject`, `undeleteObject`) asks for an active cell first; `respawn` runs when a cell becomes active.
- README: "The lanterns can do this in every version with the boats, 5.31 to 5.39. The gap itself is older, but I found nothing in the game's own files that would trigger it far away from you."
- Not made: an emulator case with a scripted item given to somebody far away.

### 2026-12-23 11:09 CST: opus-work, The owner wants a boat reset in Mod Config; and a fault: chests forgotten after a load

**Owner (11:03): "well lets also make some part show in the Mod Config appropriate menu to reset boat positions".** So 5.40 = 5.39 + the crash fix + this reset. Asked before that: do boats go home by themselves? No: every script of the mod read, no such rule; a boat stays where it was left, also in the save.

**A second real fault, found while reading, proven from saves of my runs (RPCS3) and from the code: the boat mod loses track of the storage chests.**
- `global.lua` `onLoad` drops every boat "placed by a plugin" whose object is not valid. Global scripts run `onLoad` at their first use after the whole save has been read. On this port a far area is put away as soon as its saved references are read, so its boat is not valid at that moment. On a PC it is. The entry goes, and with it the numbers of the chests. When the player comes back, `discoverCargoBoat` makes a new entry and `cargo.lua` new, empty chests; the old ones, with whatever was in them, stand at the same spot and stay behind when the boat leaves. The same for lanterns.
- Evidence: `claude/v536/run/out/soak-saves/212516.omwsave` (5.38): Ebonheart 10 chests instead of 5, Gnaar Mok 2 instead of 1, lanterns 2 instead of 1, pairs at exactly the same place. `stuck-on/left` (5.39): after a load away from there the mod knows only canoe and gondola, the entries of Dagon Fel and Ebonheart are gone. In 5.38 areas often stuck in memory hid it; 5.39 puts them away properly, so there it happens after every load far from the boat.
- In 5.31 to 5.39. Nothing is deleted: the things are in the old chest. Tools: `claude/v540/park/boatthings.py` (what stands there), `fleetinsave.py` (what the mod knows).
- Cure in work (only scripts of the boat mod, the program `script540q` stays): keep the entries at load, take forgotten chests and lanterns back, reset page in Mod Config. Files: `claude/v540/mods/`.

**First package of 5.40 (crash fix only) is built**: `outputs/OpenMW-5.40/Morrowind-HD-PS3-05.40-Crash-Fix.pkg`, 777,082,720 bytes, sha256 `2588f05b8ba5b54b5a76905b22118b7a08f3edd340f0e1ceec9701cf3118d52a`. Not handed over; it will be built again with the scripts.

### 2026-12-23 11:36 CST: opus-work, Boat scripts of 5.40: written and tested in a stand-in world; crash fix holds in two more runs

**Owner, about 11:03: "well lets also make some part show in the Mod Config appropriate menu to reset boat positions"; about 11:34: "once you have completed running the final tests on 5.40, pause everything here - including the goal".** So 5.40 = 5.39 + crash fix + reset page + chests stay with their boats; after its final tests: results, then timer off, recorders off, registry `done`.

Boat scripts written: `claude/v540/boats/boats.py` (changes to 5.39's scripts) and `claude/v540/boats/new/scripts/Watercraft/` (`areas.lua`, `strays.lua`, `settings-menu.lua`); assembled by `claude/v540/mods/make540.py` (345 files, 3 of them new; only files of the boat mod differ from 5.39). Page "Watercraft settings" stands right below "Watercraft" in Mod Config (the list is alphabetical).

**Host fixture** (not a game run): `python -B claude/v540/boats/host/run.py`: the real global scripts of 5.39 and 5.40 in a small stand-in world (`host/world.lua`: areas that are put away, objects out of reach then, teleports a frame later, saves). 101 checks passed, 0 failed. 5.39's scripts show the fault there (10 chests after a load far away, 4 lanterns); the new ones keep 5 and 2 over three loads and a walk, put two sets of an old save together without losing an item, bring a boat home from near, far, after a load and with a menu open, leave it alone while the player stands on it. The test found one mistake in my reset (the stored place of a boat put away without a load in between was out of date): fixed (`stash()` before the loop).

**RPCS3, crash fix** (link `script540q`, scripts of 5.39): `lantern540` DONE 30 steps, `folk540` DONE 50 steps (two nights in three towns): 0 access violations, 0 "Execution of script", 1 and 2 scripts stopped when their area was put away, all of them boat lanterns; `split539` (split screen, 5.39) DONE 28 steps, 0 problems.

Waiting: `dawn540`, then `chests540` and `oldchests540` (new plans `chests`, `oldchests`, `boatpage`; steps `chests`, `fill`, `reset` in the probe), then the rest of the list. Recorder `watch_others.py` started again (it stops after ten hours).

### 2026-12-23 11:42 CST: opus-work, 5.40: package tools and texts ready, waiting for the emulator

Everything for 5.40 except the emulator runs of the boat scripts is ready; the other project's emulator (pid 51628) has had the slot since 11:27, `dawn540` waits.

- Queue (`queue539.txt`): 58 `dawn540`, 59 `chests540`, 60 `oldchests540`, 61 `boatpage540` (starts at the title screen; steered by hand with live.py, waiter `until_step.py`), 62 `boatpagehand540` (wand), 63 `chestskept540` (switch file `boat-storage-original`, `--patch claude/v540/boats/original.py`), then the rest as before. Evaluation: `python -B claude/v540/boats/evaluate.py NAME...`.
- Package tools extended (`claude/v540/release/package540.py`, `finish540.py`): 1,220 files, 3 new; trial without building (`--dry`, `claude/v536/logs/dry540b.log`): only the program, its table and the 12 boat files differ from 5.39. New name `Morrowind-HD-PS3-05.40-Boats-and-Crash-Fix.pkg`. The first, never delivered package was moved to `claude/v540/release/first-package/`, its receipt to `…/v540-package-script540q-first`.
- Texts: `claude/v540/release/texts/README.md` (gaps `{PRESS}`, `{PEOPLE}`), `fixed.json` (switch table, console checks 10 to 13, "Find a boat"), `Tests.draft.md` (gaps `{BOATS}`, `{PAGE}`, `{FAULT}`, `{NIGHTS}`, `{REST}`, `{CHANGED}`, `{NOT}`).
- Other mods looked through for the same pattern (saved data dropped at a load because an object is out of reach): inventory, NPC Schedule and AURA do not do that; only the boats did.

### 2026-12-23 12:17 CST: opus-work, 5.40: chests and reset pass their first emulator run

**RPCS3, link `script540q`, scripts of 5.40 (`--mods 540`), `chests540`** (12:03 to 12:16, DONE 98 steps, 0 script errors, 17 known "no skeleton" lines, 8 refused draws of the known kinds, no allocation failure; evidence `claude/v536/run/out/chests540`, evaluation `claude/v540/boats/evaluate.py chests540 --all`):
- Ebonheart: five chests with 31 gold and two lanterns, the same objects in the same places after a walk with the area put away and after two loads far away (5.39's scripts make ten there).
- Reset with the player on the gondola: `moved=0 home=3 used=1`, it stays. From beside it, from Balmora with the area put away, and after a load in Balmora: `moved=1 home=3`, the gondola lies at its place (difference 0.0, 0.0, yaw 0), chest and lantern at their places on it, the gold in it. It sails afterwards.
- Pictures: `claude/v536/run/out/chests540/sheet.jpg`.

**RPCS3, scripts of 5.39 on the new program, `dawn540`** (11:56 to 12:03, DONE 19 steps): 0 access violations, 0 "Execution of script"; Balmora 17 people (5.39: 16), Ald-ruhn 26 (26). `folk540` against `folk-on`: the same people at the same places in all twelve looks, apart from who is just coming or going.

**Follow-up, not for 5.40:** a boat that is still gliding when the player leaves by a door or a journey goes on being calculated on the player's side until it has come to rest: 2.8 ms a frame against 0.45 ms near the boat in the emulator, for up to a minute (`PS3Hull scope` lines of `chests540`; the same in `lantern540` with 5.39's scripts).

Proofreading: a companion left in a boat far away cannot be taken for dead like a chest was taken for gone: areas with somebody who carries `passenger.lua` are never put away (`sPs3HelperNames` in `claude/v539/park/build255.py` does not name it).

### 2026-12-23 12:41 CST: opus-work, 5.40: old saves heal; page in Mod Config was empty when opened again, corrected

**RPCS3, `oldchests540`** (12:16 to 12:23, DONE 38 steps, 0 script errors; evaluation `claude/v540/boats/evaluate.py oldchests540 --all`): the save of the 5.38 soak with doubled chests heals on the first visit. Ebonheart 10 chests with 1,023 gold become 5 with 1,023, Gnaar Mok 2 chests and 2 lanterns become 1 and 1 with 3 gold; the same after a save, a load and a second visit. `BOATS_RESET moved=0 home=4`.

**RPCS3, `boatpage540`** (12:23 to 12:36, steered live; ended by its time limit, no DONE):
- Title: the page is there, right below "Watercraft - Move rowing", the button answers "Load a saved game first."
- In the game: button by pointer (left stick, Cross): `BOATS_RESET moved=1 home=3 used=0 missing=0`, answer "Back at the home dock: Dunmer gondola. / Was there already: Canoe, Dunmer rowboat, Imperial skiff.", the boat lies at its dock behind the window.
- **Fault found: the page is empty when Mod Config is opened again** (first showing after a window that showed it was closed; a second selection brings it back). Cause, read in the sources: a closing window hides everything in it before it lets the page go (`WindowBase::setVisible(false)`, then `onClose`, `detach`); MyGUI keeps "hidden" in the page's root, and `WidgetExtension::updateVisible` asks that root when the page is attached again, so all its children become invisible until the next update. The standard pages (`omw/settings/menu.lua`) are rebuilt in the frame after they are shown and therefore never show it.
- **Correction** in `claude/v540/boats/new/scripts/Watercraft/settings-menu.lua`: the page's table has `__index`; when the engine asks for `element`, the page is updated in the next frame, without the old answer. The pattern of `menu.lua`.
- **Host fixture** `claude/v540/boats/host/page.lua` with the engine's rules for hidden windows: old script 8 of 20 checks fail (all "opened again"), new script 20 of 20. `run.py` runs it after the 101 checks.

Waiting: `boatpage540b` and `boatpagehand540b` (queue lines 63, 64; the second with `claude/v540/boats/underwand.py`, which puts the button under the emulator wand's fixed pointer). `boatpagehand540` had been prepared with the old script; `stop_at_start.py` ends it right after its start. Package being built with the corrected page meanwhile: `claude/v536/logs/package540b.log`.

### 2026-12-23 12:51 CST: opus-work, 5.40 handed over (c686da51); page test passed

The owner asked for the package at once ("give me the pkg ill test", 12:42). Handed over at 12:49 with a link in the chat, before the texts were finished.

- `outputs/OpenMW-5.40/Morrowind-HD-PS3-05.40-Boats-and-Crash-Fix.pkg`, 777,100,736 bytes, sha256 `c686da51bbbf18fe3be5dfbf728b8283b8ea54c8dab7a2831072e7aa51f5552e`, EBOOT `f7aecf22…` (link `script540q`); log `claude/v536/logs/package540b.log`, receipt DIAG `v540-package-script540q`. 15 files differ from 5.39 (12 boat files, PARAM.SFO, EBOOT.BIN, eh-tables.bin).
- **RPCS3, `boatpage540b`** (12:44, page's script as delivered, steered live): title: page shown, Mod Config closed and opened again, page there again (`live/06-reopened2.jpg`); after loading and rowing away: page there on the first showing (`13-gamepage.jpg`), button: `BOATS_RESET moved=1 home=3 used=0 missing=0`, answer line right (`14-now.jpg`), boat at the dock with chest and lantern (`15-closed.jpg`).
- `boatpagehand540` (old script) was ended by `stop_at_start.py` right after its start; no evidence.
- Up in the list: a press directly after Mod Config opens is sometimes swallowed, so the README does not name a number of presses.

### 2026-12-23 12:57 CST: opus-work, 5.40: the page works with Move and Navigation too; final tests running

**RPCS3, `boatpagehand540b`** (12:52 to about 12:58, link `script540q`, files of 5.40, button moved up by 18 pixels so that the emulator's fixed wand pointer is on it, steered live; pictures `claude/v536/run/out/boatpagehand540b/live/`):
- Pause menu with the wand's START, to Mod Config and the page with the Navigation controller's D-pad and Cross.
- Wand's Cross on the button: "Back at the home dock: Dunmer gondola. Was there already: Canoe, Dunmer rowboat, Imperial skiff."; T: "Was there already" for all four. Circle on the wand closes the window.
- Opened again: the page is there, without the old answer.

Release folder finished 12:52 (`finish540.py`): README.md, Tests.md, Test-results.json (9 runs), source zip (881 files), SHA256SUMS. Do not change it any more.

**Final tests of 5.40 running** (queue lines 65 to 73, all `--mods 540`): `chestskept540, twin540, lantern540b, lanternkept, folkkept540, boarding540, loads540, hand540, vivec540`; then `soak540` by itself (`soak540.sh soak540 20 1.1`, starts two minutes after the other project's emulator is off). After that: report in the chat, then pause everything (owner, 11:34).

### 2026-12-23 13:38 CST: opus-work, 5.40 final tests: switch file for the chests checked; twin540 to be repeated

**RPCS3, `chestskept540`** (13:02 to 13:15, DONE 98 steps, 0 script errors, link `script540q`, files of 5.40 with the switch file `boat-storage-original`): the switch file brings the old handling back, and with it the fault in the real game: Ebonheart 5 chests, after the first load far away 10, after the second 15 (lanterns 2, 4, 6); the gold stays in the first set. Counterpart `chests540` without the file: 5 and 2 throughout. The reset button joins the sets even then (gondola 2 chests -> 1, gold kept).

**`twin540` invalid** (13:22 to 13:34): only step 9 of 34 before its time limit. Reading Morrowind.esm took 223 s instead of 16, everything else in the same proportion; the disk or the PC was overloaded (the other project's emulator ran from 13:24:24). No error in its log. Repeated as `twin540b` at the end of the list; all remaining runs now have `--limit 700`.

### 2026-12-23 14:06 CST: opus-work, 5.40 final tests: lantern scripts compared with and without the fix

**RPCS3, `lantern540b`** (13:42 to 13:55, link `script540q`, all files of 5.40, `--released`): DONE 30 steps, 0 access violations, 0 "Execution of script", 1 `WC_Light` script stopped when Sadrith Mora (17,4) was put away (`CELL_PARK_SCRIPT`), one lantern at its place on the gondola in every look. Reader of the running scripts: 0 entries for places not in memory.

**RPCS3, `lanternkept`** (running since 13:59, the same with the switch file `park-scripts-kept`): at 14:03:28 the reader shows one `WC_Light` entry whose object is gone, standing on memory that now belongs to something else (its position reads -19089,-57930,900 instead of the gondola's). So the fault of 5.31 to 5.39 is there with the old handling and gone with 5.40's, on the same program.

### 2026-12-23 14:08 CST: opus-work, 5.40 final tests: park-scripts-kept shows the old fault

**RPCS3, `lanternkept`** (13:59 to 14:07, DONE 30 steps, link `script540q`, files of 5.40 with the switch file `park-scripts-kept`): 4 "Execution of script "WC_Light" failed" lines (`moveTo requires an object in this loaded cell…`, 3 × `vector::_M_range_check`), one entry on memory given away; no crash this time. The lantern also stays behind when the gondola is rowed on (1,152 units behind it in the last look), with the fix it goes along. Same route without the file (`lantern540b`): 0 lines, lantern at its place. The two switch files therefore do what the README says.

Overview of all final tests beside 5.39: `python -B claude/v540/release/final540.py` (about 8 s).

### 2026-12-23 14:41 CST: opus-work, 5.40: no new load from video memory; tests wait for two other emulators

**Static check (host, not a run) of the 5.40 program part `cellstore.cpp.obj` (4d7d1feb) against 5.39's (d4555b5d)** with `claude/v536/build/load_kinds.py`: one more `lwa`, none more of `lha`, `lvlx`, `lvrx`. It stands in the new loop right before the `printf` of the `CELL_PARK_SCRIPT` line and reads `276(r1)`, the length of the cell name on the stack, so main memory. The new loop works on the cell's live objects before the packed copy goes to video memory (`ps3ColdBlob` comes after it). No new access to video memory in 5.40.

**Waiting:** since 14:06 no test of mine could start. The Mario Kart project's emulator (pid 57248) has run without a break since 14:00:03, and since 14:09 a second project (`H:\SMGPS3`) starts one as well. Order of the remaining list changed: `folkkept540` (already prepared, waits for the slot), `loads540, twin540b, boarding540, vivec540, hand540`, then `soak540`.

### 2026-12-23 15:01 CST: opus-work, 5.40: folkkept540 dropped (PC out of memory while waiting), waiting loop hardened

**`folkkept540` never started and is dropped.** It waited from 14:07 to 14:58 for the emulator; then the look for other emulators (`Get-Process` in the launcher) failed with "Insufficient memory to continue the execution of the program": the PC was out of memory (commit limit 36.8 GB; two other emulators, WSL and a language model server ran). It was only the counter-check with the old handling (`park-scripts-kept`) in the towns; the same check exists for the lanterns (`lanternkept`), and the towns with the new program without the switch are done (`folk540`: two nights, three towns, 0 faults). So whether scripts of townspeople also ran on in 5.39 stays open; it does not matter for 5.40.

`claude/v536/run/go.py` (copy before: `claude/v540/before/go.py.20261223-1500`): a failed look is not an answer, it looks again; a run that ended before the emulator began is repeated, up to twelve times. Tried in PowerShell with simulated memory errors. Next in the list: `loads540` (waits), `twin540b, boarding540, vivec540, hand540`, then `soak540`.

### 2026-12-23 15:06 CST: opus-work, PAUSED on the owner's word; results of 5.40's final tests and what is open

**The owner, 15:04: "pause now / stop all processes here".** Everything of this session is off: test list, waiters, recorders, the soak's waiter, the hourly timer (`0d55f0b1` deleted), my emulator (59624, ended 15:05:11). Not touched, because not mine: the emulator of `H:\SMGPS3`, the owner's PlayStation Real app. Emulator folder checked with `go.absent()`: clean; pad profile `79c943fa…`, "Console time offset (s): 0", "Background input enabled: false"; `claude/rpcs3.lock` gone; no `beside-others`.

**5.40 in the emulator (RPCS3, never the console), what counts:**

| Run | What | Steps | Script errors | Crashes | Least free MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| `chests540` | chests with their gold after loads far away, reset from beside, far away, after a load | 98 | 0 | 0 | 43.1 |
| `oldchests540` | save of 5.38 with doubled chests: 10 -> 5, gold 1,023 kept | 38 | 0 | 0 | 41.3 |
| `boatpage540b`, `boatpagehand540b` | reset page with DualShock 3, with Move and Navigation | 21, 21 | 0 | 0 | 48.4 |
| `lantern540b` | lanterns at nightfall, area put away | 30 | 0 | 0 | 47.1 |
| `folk540`, `dawn540`, `lantern540` | the new program with 5.39's files: two nights in three towns, mornings, lanterns | 50, 19, 30 | 0 | 0 | 42.2 |
| `chestskept540` | switch file `boat-storage-original`: the old fault is back (5 -> 10 -> 15 chests) | 98 | 0 | 0 | 42.1 |
| `lanternkept` | switch file `park-scripts-kept`: the old fault is back (4 errors, lantern stays behind) | 30 | 4 | 0 | 45.9 |

Copied draws compared: 14,911 in these ten runs, none different.

**Without a result:** `twin540` (1080p 3D: 9 of 34 steps, disk overloaded, time limit), `folkkept540` (never started, PC out of memory; dropped), `loads540` (ended by me 40 s after its start on the owner's word; the queue log says 0, that means nothing).
**Not run for 5.40:** six loads in a row (`loads540b`), 1080p 3D (`twin540b`), boarding and leaving five times (`boarding540`), Vivec (`vivec540`), inventory with Move and Navigation (`hand540`), the one-hour run (`soak540`). The first and third use boat files that 5.40 changed; the others use files that are the same as in 5.39. **There is no long run of 5.39 or 5.40 at all** (`soak539` never ran either): the memory gain of 5.39 over hours is unproven in the emulator too.

**To go on later (only on the owner's word):** `claude/v536/run/queue539-not-run.txt` holds the five lines: `bash claude/v536/run/queue.sh claude/v536/run/queue539-not-run.txt` (background), then `bash claude/v536/run/soak540.sh soak540 20 1.1`; recorders `watch_others.py`, `hostload.py`, `scripts_watch.py 2`; table `python -B claude/v540/release/final540.py`. Compare the soak at the dock with `soak-long` (minute 0/3/18/27/37/61: stuck places 0/3/3/13/24/24, free 54.1/42.5/39.7/37.1/31.8/32.2 MiB).

**Two emulators at the same time (more than 5 s), 2026-12-23 from 05:30 on** (from `claude/v536/logs/other-emulator.log`; all Mario Kart project unless named): 05:31:25-05:31:32, 06:18:53-06:20:34, 06:53:43-06:56:11, 07:06:13-07:08:52, 07:15:09-07:19:08, 07:29:05-07:32:49, 08:26:14-08:29:36, 09:09:06-09:11:47, 09:25:11-09:27:37, 10:11:07-10:12:23, 11:00:03-11:05:57, 11:15:01-11:19:28, 11:20:40-11:33:43 with short breaks, 12:26:53-12:36:53, 12:44:10-12:52:11, 12:54:42-12:57:37, 13:02:15-13:10:04, 13:11:49-13:15:31, 13:24:24-13:34:11, 13:48:04-13:56:25, 14:00:03-14:06:38, 15:04:39-15:05:11 (Super Mario Galaxy project). So no frame rate of these runs may be used.

**Follow-ups, none started, none promised:**
- A boat still gliding when the player leaves by door or journey goes on being calculated on the player's side until it rests (2.8 ms a frame against 0.45 beside the boat, up to a minute; same in 5.39).
- Area Bitter Coast Region (-3,-8) is put away and brought back about every 36 s.
- Console: `wand_menu_button … pad=0|1` for the drop button; cells held as `moved` (8 to 17); three cells kept only by a leftover wander order of NPC Schedule.
- With the wand, Cross in the game's other windows (message boxes, resting, dialogue, travel, training) clicks where the pointer stands although the bar names OK/Select/Travel; the wand's Square/Triangle and the Navigation's Cross on a highlighted button in the game's own windows; the pointer in questions asked while a save loads.
- Cosmetic: description outside the inventory windows one pointer movement old; the box that keeps the old number after a companion drank; last row's description at the DualShock 3's pointer; entry under the hidden pointer lit in the menus; pointer on the loading picture; pointer in the corner until the stick is first moved; a row not lit after a very short flick; tooltip that stays after a change of category; two untextured pieces on two rare outfits; hands and oars outside the first-person picture at rest pitch.
- Memory and speed: the loading picture (2 MB) that sometimes stays; `parked_state_bytes` counter; ripple sources that hold the boat's own area; canoe collision mesh of 3,150 triangles; upstream blend-controller leak (worked around); plan items F-3 to F-11, OpenAL bsinc, script-window references.
- Other: `mode == 'Barter'` in the inventory's sort; nested elements left by the settings script's `resetPlayerGroups`; other on-demand windows missing from the Lua window list; "World view" not available in the new interface; the engine check behind `Ps3Exit`; a hidden lantern left behind on long daytime trips; assisted landing places never found without the navigation mesh; view tied to the hull heading; books not compared with 5.38's program; `splitscreen/README.md` line 17 names 2,048 instead of 1,024 units.

# Work order for 5.36 and after: Watercraft, Inventory, memory, frame rate

Written 2026-12-21 by the mapping session ("OpenMW PS3 optimization handover", Claude Fable) for the Opus 5.6
max-effort session that does the work. The owner asked for the mapping first and the work second.

**How to use this file**

- This file is the plan. Do not rewrite it; if a finding changes the plan, add a dated note under section 13.
- Keep `claude/v536/PROGRESS.md` current: one dated entry per finished step, with the evidence path and the result.
- Keep your entry in `claude/v536/RESUME.json` current (section 12). The owner asked that the work pick itself back
  up after a usage limit.
- Your memory index (`MEMORY.md`) is loaded for this project. The notes named in this file are in that folder.
- The four reports this plan was built from are in `claude/v536/evidence/reports/`: `codex-experiment-ledger.md`,
  `link-audit-5.35.md`, `inventory-memory.md`, `console-logs.md`. Read them; they carry the file, line and log
  sequence references this plan leaves out. The readers' helper scripts are in `claude/v536/tools/`.
- Sections 1-4 are rules and facts. Sections 5-9 are the work. Section 10 is the order. Section 11 is the release.

---

## 1. What the owner asked for (2026-12-21, their words)

1. "check against work performed here first and compare against work performed by codex of recent to avoid any
   duplication of efforts or repeats of failed attempts at optimizations, all while encorporating the best proven
   working functionalities together for single packages."
2. "we need the watercraft mod completely optimized and working. It needs to allow for all expected functionality,
   the ability to do 1st and 3rd person rowing with a free motion camera, and with fixes for whatever the land
   collision is causing"
3. "we need the expanded inventory mod completely optimized and working."
4. "we need to maximize our memory optimizations for free system/kernel memory, close any leaks, and achieve the
   highest sustained fps at all times in any setting."

Later the same day: "set both this chat and the hand off opus chat to automatically pick back up if we hit 5hr
limits" (section 12).

Item 1 is done as far as mapping goes: sections 3 and 4 are its result. Items 2-4 are your work.

---

## 2. Rules in force

Owner rules (from `claude/HANDOVER-2026-12-20.md`, still in force):

- Don't push or commit without asking.
- The owner's email and `psreal.cfg` (PC IP + PSReal key) stay private: never use `psreal.cfg` in emulator runs,
  never quote it, config pulls stay local.
- Hand over a package before running a test route or soak.
- New sound systems ship off by default.
- No untested Move/GEM changes.
- Risky render features ship opt-in or with kill switches.
- Changes must look identical or sit behind a switch file. Check every display profile, 2D included.
- PIC1 is always the owner's picture (accddfd6).
- Ask before changing the console (for example FTP-pushing switch files).
- Timing runs only on a quiet host: no WSL builds or links and no disk-wide scans while an emulator timing run
  holds `claude/rpcs3.lock`. Search only named files and folders during any emulator run.
- An owner's direct request for a package overrides the quiet-host rule.

From the Codex handover (`claude/HANDOVER-2026-12-21.md`):

- The owner did not authorize a remote game install or launch on the console. Do not install, launch or FTP
  anything to the console. Build packages into `outputs/` and say they are ready.
- Keep each release's executable, `USRDIR/eh-tables.bin` and data together. Use fresh labels for new builds.
  Preserve archived evidence.
- The next package number must be above 05.35. This work order assumes **05.36**.
- Build entry for the Codex line: `splitscreen/build_slot.py` (shared quiet-host lock).

Hardware rules that have frozen the console before (memory notes `ps3-rsx-load-rules`, `ps3-mrt-register-stall`,
`ps3-ds3-gem-freeze`, `ps3-librsx-overrun-freeze`):

- Never use lha/lwa or misaligned PPU loads from video memory.
- Any draw after the HUD flush runs on the two-eye MRT surface and needs a fragment program with num_regs >= 3.
- No GEM call may be reachable while the GEM module is unloaded (DualShock 3 play).

Evidence rules:

- Keep three classes apart in every result you write down: physical PS3, RPCS3, host fixture. Never present an
  emulator number as a console number.
- Two EBOOTs can differ by ~10 % in the emulator from code layout alone (memory note `ps3-emulator-layout-noise`),
  and repeat runs of one image differed by 2.4 FPS in Codex's lab. A/B a change on ONE link with a switch file, or
  judge it by counters and per-phase microseconds, not by FPS between two links.
- The stock "save" and "physics" gates fail on every run of the 5.26-5.35 line for a known legacy reason
  (`phase=world` filter). Codex's narrower checks are in `splitscreen/perf/lab/gates535/`.

---

## 3. Where the two lines stand

Both lines worked on 2026-12-20/21 under the same title (OMWP00010), which is why the numbers overlap:

| Release | Line | What it is |
|---|---|---|
| 5.13-5.21, 5.25, 5.26 | Claude (PSReal) | storm, effects fix, HUD fix, swing store, interpreter cache, timer sampling |
| 5.22-5.24, 5.26 split | Codex | SplitscreenMP previews |
| 5.27 "Clear View" | Claude | scene i: Ald-ruhn windows stored (link r527b) |
| 5.27 "Solo" | Codex | Claude 5.26 link + Claude's 5.27 scene + Codex renderer/scene/game cuts |
| 5.28 | Codex | split camera, free roam, sweep watchdog |
| 5.29, 5.30 | Codex | optional or held back (descriptor trim; scanout sharing) |
| 5.31 | Codex | Watercraft and Inventory Extender Redone ported |
| 5.32-5.34 | Codex | helm input, native ray, row retention, deferred animation clips |
| 5.35 | Codex | native hull plan, bounded rows, UI vertex bridge, wand look. **Never run on a console.** |

So 5.35 is already the merged line: it is Claude's 5.26 link (`psreal-balmora-delivery-v513-r526a`) plus Claude's
5.27 scene changes plus Codex's work. Build 5.36 on it. The slot-by-slot audit is in section 3.1.

- 5.35 package: `outputs/OpenMW-5.35/Morrowind-HD-PS3-05.35-Watercraft-Inventory.pkg`
- 5.35 link receipt: `openmw-ps3/artifacts/diagnostics/psreal-balmora-delivery-v513-split520-tide535a/result.json`
- 5.35 release notes and tests: `outputs/OpenMW-5.35/README.md`, `Tests.md`, `Test-results.json`
- Codex lab: `splitscreen/perf/lab/<name>/` (one folder per experiment), base `splitscreen/perf/base526.py`,
  packaging `splitscreen/package.py`
- Mods are generated, not stored: `splitscreen/perf/lab/tide535/flow.py` `stage()` applies layered Python
  transforms (`refresh/mods/{watercraft,inventory}/stage.py`, then helm, voyager, mariner534, slides534, helm535,
  bag535, tide535) to pinned archives in `C:\Users\Kevums\Downloads` (Watercraft 1.0, Inventory Extender Redone
  1.3.0) and `vendor/OpenMW-UIToolkit-1.4.18.zip`. Staging to a scratch folder reproduces the exact 5.35 payload
  (341 files; the function asserts its own hashes).
- The last console evidence is for **5.34**. Nothing in 5.35 has console evidence.

### 3.1 Link audit of 5.35

Read-only audit of `tide535a` (5.35) against `psreal-balmora-delivery-v513-r527b` (Claude 5.27), by hashing the
unit folders and matching both receipts. Nothing was rebuilt.

- **5.35 contains everything in Claude's 5.27. No Claude change is missing.** Of 104 replaced-object slots, 85 are
  byte-identical, 16 are Claude's unit plus a Codex patch on Claude's exact source, 3 are Codex-only (game 291
  npc, 343 spellcasting, 354 character). 5.27 itself is 5.26 plus scene i only.
- Slots where Codex patched on top of Claude (the unit to continue from is the Codex one):

  | Slot | 5.35 unit | Claude parent |
  |---|---|---|
  | game 233 scene | `splitscreen-stall-scene-528-a` | `claude-untextured-scene-v527-i` |
  | RSX 4 backend | `splitscreen-backend-526-bridge535a` | `claude-timer-sample-backend-v526-a` |
  | RSX 5 device | `splitscreen-device-526-shift1` | `claude-hud-fix-device-v520-a` (HUD fix 3 is inside) |
  | components 438 sink | `splitscreen-sink-526-pack-a` | `claude-timer-sample-sink-v526-a` |
  | components 437 UI bridge | `splitscreen-ui-bridge-535-a` | `claude-ui-textures-v4` |
  | game 1 renderingmanager | `splitscreen-range-526-a` | `claude-night-brightness-rendering-v1` |
  | game 2 animation | `splitscreen-animation-strand534-a` | `claude-effects-animation-v514-a` |
  | game 76 settings | `splitscreen-settings-523` | `claude-menu-settings-v496-c` |
  | game 44, 56, 81, 183, 347, 355, 362, 366 | `splitscreen-game-535-tide-a` | Claude/PSReal units of the same members |

- Identical in both: sky `claude-storm-sky-v514-g`, particle `claude-storm-particle-v514-e`, parking
  `claude-cell-parking-v6` + `claude-cell-search-v515-a`, MyGUI quiet unit, OSG state cache, Bullet 85, all 63
  Move input changes, allocator `build-504-v515interpb` (fe28a88c).
- **`claude-actor-cull-backend-v528-a` was never built or run.** Only `claude/v528/backend/build_backend.py`
  exists. Its nine edit anchors each occur exactly once in the 5.35 backend source, so it should apply as text.
  It is an untested candidate, not a proven one.
- Resident vertex programs are in the 5.35 backend, off (`vp-resident-on`).
- Codex changes that are on by default without a kill switch: sparse ancestor marking (scene), the 810p Adaptive
  step (device), the Watercraft clip index (animation), three SDL wraps at link.
- `USRDIR/config/` ships the same 11 switch files as 5.27: `direct-eyes`, `fast-actor-cull`, `ground-overlap-off`,
  `no-reduced-zcull`, `ordinary-census`, `retained-actors`, `retained-statics`, `retained-terrain`,
  `single-traversal-stereo`, `tiled-depth-zcull`, `triple-buffer`.
  **`ordinary-census` forces the parent-cull timers on every frame, so the 5.26 scene timer sampling does nothing
  in the shipped package** (section 8, item F-0).
- Size: the 5.35 image loads 85,632 bytes less than 5.27 (57,467,288 against 57,552,920) despite 220 KB more
  code, because Codex's linker script drops the unused service-name table (348,544 bytes). EBOOT 16,732,784
  bytes, `eh-tables.bin` 9,362,592.
- Not verified by the audit: that the Codex objects were compiled from the sources beside them (hashes of source
  and object match the receipts; nothing was recompiled), and how the two mods are switched on.
- Codex's backend also carries draw-product (matrix) reuse and a FixedUi change with no switch name.
- Full digests for all 104 slots of both links: `claude/v536/evidence/link-audit-slots.json`.

Conclusion for "one package with the best of both": **5.35's link is the base. There is nothing of Claude's to
merge back in.** What is left to decide is which unshipped candidates (4.2) earn a place.

---

## 4. Do not repeat, and what is still open

### 4.1 Tried and rejected: do not rebuild these as they were

| Item | Line | Result |
|---|---|---|
| Allocator slack reuse (5 attempts), resource-load lane | Claude | no gain or worse (`ps3-v489-slab-reuse`) |
| Structured data in video memory | Claude | console load rules forbid it (`ps3-rsx-load-rules`) |
| Animation rotation keys | Claude | already compact, 0 gain |
| Lua bindings rebuilt for size | Claude | already mostly -Os; estimate void |
| Compact deferred-UI queue (`queue`) | Codex | -1 MiB, but 14.08 -> 8.58 FPS |
| WorldLit constant batching (`material`) | Codex | 10.45 vs 11.88 FPS |
| Draw-cache copy deferral (`submit`) | Codex | 13.46 -> 12.26 |
| Resident-distance reuse (`urgency`) | Codex | slower; the phase is only ~0.085 ms on the console |
| Inline raster writer (`raster534`) | Codex | us per draw rose in both modes |
| 5.30 bundle: `ring` + `dwell` + `inputcost` | Codex | 15.86 -> 14.33, 13.46 -> 11.95 |
| Per-eye terrain occlusion (`terrain`) | Codex | rejected nothing |
| SPU two-eye upscaler (`spu`) | Codex | 14.9-16.3 ms against a 6.27 ms budget on the console |
| Lazy controller clones (`sails`) | Codex | slower; replaced by `strand534` |
| `speed`, `views` | Codex | replaced by `stride535`, `bag` |
| Deferred prison chests; transient container scripts | Codex | under 1 MiB each, behaviour risk |
| Armour retry for untextured parts by default | Claude | slower at night; opt-in `untextured-parts-on` only |

Most of the Codex "slower" results are single emulator pairs inside the 2.4 FPS noise. Read them as "no proven
gain", not "proven harmful". Do not spend time re-running them; the two exceptions are in 4.2.

### 4.2 Built or half-built, never decided: candidates

| Candidate | What exists | What is missing |
|---|---|---|
| `stride535` (member 354: one max-speed query per NPC) | signed link on 5.34, 131,072 host cases identical | any game run |
| `bones535` (member 233: compact actor-cull items) | link, two runs; actor cull 2,087 -> 1,842 us in one block | repeats, a packed control |
| `terrain535` (RSX 4: memoise terrain-merge layer count) | source, tests, switch `terrain535-original`; console counter says 43 merged layers a frame could be skipped | build, run; pins the 5.34 backend |
| `emit` (RSX 4: grouped point-light upload) | 7,378 host cases identical | native build; targets the console emit cost (5.45 -> 16.47 ms in slow stretches, `late531`) |
| `scene531` (skip terrain VP reload when only the FP changes) | source, host test, switch `terrain-vp-off` | native build |
| Resident vertex programs (`vertex.py`, `Resident.inc`) | **already in 5.35, off** (`vp-resident-on`) | an isolated A/B; Claude's F5 |
| `descriptors` (5.29 `.opd` compaction) | +1.25 MiB kernel at boot, full audit | cause of the over-under slowdown (may be layout noise); relink on 5.35 |
| `prefix` (53 full UI packets, rest compact) | +1 MiB kernel at boot; 11.60 vs 11.88 | a large-menu test of the compact tail |
| `defer534` / `inputcost` (queue Move log events) | host replay: flushes 2,727 -> 56; console trace showed ~2 ms gaps | a run with Move hardware (owner) |
| `icons`, `water` (members 94, 230) | PPU objects built | link; tiny expected gain (Claude's F3 small items) |
| `signature` cache (`lab/signature.py`) | 276,573 of 276,573 hits correct | a timing run without the checker |
| Claude `claude-actor-cull-backend-v528-a` | builder `claude/v528/backend/build_backend.py`; per-piece culling of stored rigid character parts, switch `actor-part-cull-off` | see section 3.1 results |

Every RSX member 4 candidate pins the older `splitscreen-backend-526-common1` source by SHA-256 and must be
re-pinned to the 5.35 backend. Members 233 and 354 are unchanged from 5.34 to 5.35.

---

## 5. Watercraft

Shipped scripts: stage the 5.35 payload and read `watercraft/content/scripts/Watercraft/`. The files that matter:
`player.lua` (helm, camera, per-frame loop), `collision.lua` (contact solver, 644 lines), `physics.lua`
(`sweepSteps`, perimeter), `shape-probes.lua`, `ps3-controls.lua` (pad and wand), `global.lua` + `bridge.lua`
(pose goes to the boat through the `WC_Bridge` MWScript), `boats/*.json`.
Native side: `lab/voyager/rays.inc` (`core.ps3HullRay`, `core.ps3BoatStep`), `lab/helm535/plan.inc`
(`core.ps3HullPlan`), `lab/tide535/Helm.hpp` (`core.ps3Helm`), all in game member 183 (corebindings.cpp); input in
member 44 (inputmanagerimp.cpp).

### 5.1 Evidence

Physical PS3:

- 5.31, Watercraft only: 548 casts took 126.61 ms (0.23 ms per cast). Kernel free 2.13-2.70 MiB.
- 5.32, both mods: out-of-memory freeze during cruise. The 96-byte size class went 35,783 -> 94,798 objects in
  about 8 s (Lua vectors and ray results); kernel free 2.09 MiB.
- 5.34, both mods (pull `20261222-033220Z`): piloting 1,343 frames in 136.61 s = **9.83 FPS**, worst 4.58.
  The cost is the main thread waiting for the Lua worker: `lua_finish` 42.8 ms mean (66-106 ms in slow
  stretches), plus `lua_sync` 8.3 ms (1.7 on foot at the same dock); rendering 24.9. Coasting near a stop:
  21.8 FPS, `lua_finish` 1.4 ms.
- The 35 `SLOW_FRAME` reports of that session: rays in the worst frame, median 1,649, largest 5,657 (the one
  slide, on `ex_t_menhir_l_01`; its collision line counts 4,094 casts). Boat motion time, median 117 ms, largest
  291. A fit over the reports gives about **30 ms + 0.044 ms per ray** (5.31/5.32, before the native calls:
  0.11-0.24 ms per ray). `frame_ms` reads exactly 200.0, the clamp, in 17 of the 35.
- The four reports taken at boarding (status READY, **0 rays**) still show 132-278 ms. In 5.31 and 5.32 the same
  reports show 1.5-6.6 ms. See 5.7.

RPCS3, 5.35 with the native hull plan active, gondola
(`openmw-ps3/reports/runtime/wp1711-v391-simulated-move-6411/20261222-035039611/openmw-wp1159.log`):

| status | rays in the worst frame | boat motion time |
|---|---|---|
| CLEAR | 372 | 63 ms |
| CLEAR | 759 | 201 ms |
| CLEAR | 2,490 | 270 ms |
| CLEAR | 3,570 | 383 ms |
| CLEAR (coasting) | 549 | 46-64 ms |
| CLEAR (coasting) | 11,088 | 1,014 ms |
| SLIDE on terrain | 6,725 | 758 ms |
| SLIDE on terrain | 17,078 | 1,453 ms |
| SLIDE on terrain | 18,226 | 1,547 ms |

- That is about 0.1 ms per ray **with the casts already issued from native code**. The cost is the engine's
  per-ray path, not Lua call overhead. 5.35's plan (`HullPlan535::run`) still calls
  `getRayCasting()->castRay(...)` once per segment.
- The ride sampled 3.29 FPS. `frame_ms=200.0` in every line is the frame-time clamp: the boat was running in slow
  motion.

Arithmetic (gondola, `boats/dunmer_gondola.json`): 22-point hull, three level hulls (21/18/15 points), probe
spacing 24, levels -55/-6/20 -> about **274 rays per sub-step**. `physics.sweepSteps` takes one sub-step per 7 units
or 0.025 rad. At the 322-326 units/s seen in the log that is about 12,700 rays per second of game time, or 1.27 s of
CPU per game second at the emulator's 0.1 ms a ray (0.56 s at the console's 0.044 ms). It cannot run in real time
at any frame rate: the frame grows until the clamp, then game time slows.

One fact sets the budget: the boat's update (`player.lua` `onUpdate`) runs on the Lua worker thread beside the
render traversals, which take about 25 ms on the console. Boat motion that finishes inside that window costs no
frame time at all. Everything beyond it is the `lua_finish` wait above.

### 5.2 Root causes

1. **Ray count per distance travelled is far above what this CPU can pay per ray.** This is true in open water with
   nothing near the boat.
2. **Every ray is a whole-world query.** `PhysicsSystem::castRay` (`mwphysics/physicssystem.cpp`) builds two
   vectors, then `PhysicsTaskScheduler::rayTest` (`mtphysics.cpp`) takes the collision-world lock and
   `btCollisionWorld::rayTest` walks the broadphase tree and runs the narrow phase. OpenMW never runs Bullet's
   broadphase optimiser, so the tree is whatever insertion order left.
3. **Contact frames multiply the count.** `collision.lua` `M.move` runs up to `contactIterations` (3) rounds of:
   full probe, hull-edge alternative (2 probes), flat-wall slide (1), `escape.build` (96+ segments, up to 8 hits
   each) plus a withdrawal probe, a 7-step binary search (7 probes), slide probe, translation probe. Each probe is
   sub-steps x 274 rays.
4. **Recovery mode turns the native plan off.** `ordered()` uses the plan only when `withdrawal` is nil. Once a
   withdrawal context exists (the hull starts in overlap), every ray goes Lua -> `ps3HullRay` one at a time, and
   `escape.allows` runs in Lua per hit. The 17,078 and 18,226 ray frames are this path.
5. **Low frame rate raises the ray count per frame** (sub-steps scale with distance per frame), so a slow frame
   makes the next one slower.
6. Lua garbage on the hit and contact paths (hit tables, `physics.copy`, `physics.interpolate`, escape contexts,
   `{x=..}` literals in `ray()` and `enteringFace`). 5.33 removed the clear-water garbage; the contact paths still
   allocate.

"Whatever the land collision is causing" is items 3-6: second-long frames on every contact with shore, dock or
shallows, and in 5.32 the memory exhaustion that froze the console.

### 5.3 Design

Keep the solver's logic and ray order. Make the rays nearly free. Three stages; stop after the stage that meets
the targets in 5.5.

**Stage 0: measure first (half a day at most).** Add a temporary native probe, behind a switch file, that times
in one call: N identical short rays through the normal `castRay` path; the same N with the lock taken once; the
broadphase walk alone; the narrow phase alone against the terrain and against one static. Run it in the emulator
at a dock and in open water. This says which part of the 0.1 ms is lock, tree walk or narrow phase, and whether
the physics worker's lock is contended during the Lua update. Also time one ride with every ray answered "miss"
without touching Bullet, so the solver's own share (Lua loops, events, bookkeeping) is known: the console fit
has a 30 ms intercept, part of which is boarding frames. Write the numbers into PROGRESS.md. The design below
holds for any split; the split only decides how much stage 1 buys.

**Stage 1: hull scope (exact same results, default on, kill switch `hull-scope-off`).**

- New native call at the top of `M.move` (and the drifting-boat call in `player.lua`), for example
  `core.ps3HullScope(boat, mask, x, y, z, radius)`: one broadphase box query
  (`btBroadphaseInterface::aabbTest`, the way `PhysicsSystem::isAreaOccupiedByOtherActor` does it) around the hull
  for this move. `radius` = hull bounding radius + travel this frame + a margin, so every ray of the move lies
  inside. Keep the objects that pass the same filter as the ray callback (`needsCollision` with the ray's group
  and mask), minus the boat. Cargo and lantern attachments stay in the list: `cargo-ray.lua` already handles them.
- Terrain: a heightfield's box covers its whole cell, so test it properly. Read the terrain heights under the
  scope box once (65 x 65 vertices per cell, 128 units apart; `PhysicsSystem::getHeightField(x, y)` is public and
  gives the Bullet shape). If the highest vertex under the box is below the lowest ray of the hull (the depth
  probe's bottom), drop the heightfield from the list. Otherwise keep it and keep the small height grid, so a
  single ray whose lowest point is above the highest vertex under that ray skips the terrain test.
- `ps3HullRay` and the plan's inner loop then cast only against the list: for each kept object, reject by box
  against the ray's box, else `btCollisionWorld::rayTestSingle` with the same `ClosestNotMeRayResultCallback`.
  An empty list means every ray of the move misses without touching Bullet. Take the collision-world lock once per
  native call, with the same lock type `rayTest` takes.
- A ray that falls outside the scope box, a different boat or mask, or a new frame number uses the old world ray.
  Never keep `btCollisionObject` pointers past the current Lua update of the current frame.
- Why the results are identical: a ray can only hit an object whose box it crosses; the list holds every object
  whose box overlaps a box that contains every ray; the closest hit over the list is the closest hit over the
  world. The one possible difference is which object is reported when two surfaces are hit at exactly the same
  fraction (order of testing). Prove it rather than argue it:
  - verify mode, switch file `hull-verify`: every scoped ray is also cast through the world path and compared
    (hit flag, object, position and normal bit for bit); log `rays=` and `mismatches=` in the `[PS3Hull]` line.
    Required: 0 mismatches over at least a million rays in the emulator ride, or every mismatch explained as an
    exact tie.
  - Codex's host fixtures must still pass unchanged: `lab/helm535/test.py` (63 situations x 4 paths),
    `lab/slides534`, `lab/keel`, `lab/voyager`. They prove ray order and bookkeeping.
- The PhysicsSystem members needed are private (`mCollisionWorld`, `mTaskScheduler`). Add the accessor in the
  unit's copy of the header or build `physicssystem.cpp` as a member; do not change the class layout. Read the
  port's real source for the member (recipe input by hash), not only `upstream/` (memory note
  `ps3-memory-candidates` has the lesson).
- Expected: open water costs one box query per move. Near shore, most rays are rejected by a few box tests.

**Stage 2: keep recovery native (only if stage 1 leaves contact frames over target).** Port `escape.allows` and
the withdrawal ray loop into the plan so `ordered()` can use it with a withdrawal context; build the escape
context natively (`escape.build`). Same differential method: compile the native solver pieces for the host with a
fake caster and compare against the Lua reference on Codex's cases plus a few thousand random scenes (boxes,
planes, posts, slopes), bit for bit with fast-math off, as `helm535` did.

**Stage 3: fewer rays (changes behaviour; switch file, default off; ask the owner before making it default).**
Only if 1 and 2 miss the targets. Options, in order: cap sub-steps per frame and carry the remainder; replace the
7-step binary search with the hit fraction of the blocked sub-step; widen the 7-unit step for hulls whose probe
spacing is 22-24.

Also in stage 1, no behaviour change:

- Remove the remaining per-frame Lua garbage on contact paths (reuse scratch tables as 5.33 `wake` did).
- `SLOW_FRAME` shows 100-128 ms of "motion" with 0 rays while boarding in RPCS3 (status READY, 38 frames) and
  132-278 ms on the console. That is section 5.7.
- `lua_sync` was 8.3 ms while piloting on the console against 1.7 on foot (10 ms in the first helm stretch). It
  is main-thread time. Find out what runs there (`player.lua` `onFrame` camera work and its ray, the global
  script's `WTP_Pose` handler and `bridge.submit` writing about 30 MWScript locals a frame, queued teleports of
  passengers and followers, wake, ripples, sound) and cut it to under 1 ms above on-foot.

### 5.4 Camera and controls

The owner wants first- and third-person rowing with a free camera. What the code has:

- Three views in `player.lua`: `CHASE` (engine Static camera placed by the script, orbit around the boat),
  `FIRST` (engine FirstPerson), `NATIVE` (engine Preview, third person around the rower). `updateCamera()` sets
  yaw = hull yaw + `orbit`, pitch and roll every frame. Pitch limit is +-1.50 rad, chase -0.65..1.2.
- DualShock 3: right stick turns the view (2.5 and 1.8 rad/s), the view button cycles views, holding it 0.4 s
  recentres.
- Move: in 5.34 the wand turned the engine's own camera, which the boat script then overwrote, so the wand did
  nothing. 5.35 sends the calibrated gyro deltas to Lua (`HelmInput::turn` -> `core.ps3Helm` bits 6-31). **This
  has never run on hardware.** The view button logic also changed in 5.35 (Nav Circle when Circle is mapped to
  spell or weapon).

Work:

1. Emulator, DualShock 3 fixture, each of the three views, on a moving boat: sweep yaw a full turn both ways,
   pitch to both limits, hold to recentre, cycle views while rowing, open and close a menu, save and load aboard,
   leave and board again, cruise on. Rowing input must never move the view and the view must never steer. Save a
   screenshot per view in 2D and in one stereo profile into `claude/v536/evidence/camera/`.
2. Look at the first-person view: is the rower's body or the oars visible, does the head clip the camera, does
   the stroke pulse fight the look? Fix what is wrong in Lua (offsets, `strokeCamera`), behind the mod's own
   settings where behaviour changes.
3. If the look is tied to the hull heading in a way that reads as "not free" (the view swings when the boat
   turns), add a mod setting for a world-fixed look, default = today's behaviour. Lua only.
4. Move path: review `tide535/__init__.py` and `Helm.hpp` for the owner rule on GEM. It must only reuse values
   the input manager already read; no new GEM call. Add a kill switch file (suggested `helm-look-original`) that
   restores the 5.34 routing. Keep Codex's host fixture (96 binding cases, 8,043 gyro steps) passing. Put the
   hardware checks in the owner's checklist (section 11); do not claim the wand works until the owner says so.
5. Make the chase view safe against other code changing the camera mode. 5.31 on the console logged 93
   `setStaticPosition can be used only if camera is in Static mode` errors from `player.lua:194` in nine seconds
   (each one a failed `onFrame`). 5.34 logged none, but nothing proves the state cannot recur: check the mode
   before placing the camera, and put it back after menus, loads, view changes and leaving the helm.

### 5.5 Targets

Emulator, gondola, Codex's ride script (`lab/games531-7-tide535aride`, `voyager/cruise.py`, `voyager/quick.py`),
plus a shore route you add (scrape a dock, beach head-on, back out, turn in place in a harbour):

- Boat motion that fits beside the render traversals costs nothing (5.1), so the numbers below are set to stay
  well inside that window on the console, which the emulator does not model exactly.
- Open water at any speed: 0 Bullet ray tests; boat motion under 2 ms a frame.
- Near shore, no contact: under 5 ms.
- Contact frames: 95 % under 20 ms, none over 50 ms. No `SLOW_FRAME` line blamed on motion.
- Ride FPS within 10 % of standing on the same boat at rest.
- 0 allocation failures; Lua heap flat over a 10-minute shore scrape; verify mode 0 mismatches.

Console (owner's run): piloting FPS at least 90 % of coasting FPS in the same place (5.34: 9.83 against 21.8).

### 5.6 "All expected functionality"

Re-run Codex's host fixtures and emulator scripts for: boarding and leaving (dock and shore exit points), helm,
each rowing pose (seated, standing, canoe, Dual Move motion rowing), cruise, passengers and crew, followers,
cargo and lanterns, towing, fleet drift after leaving the helm, contact sounds, wake and oar ripples, the
Sneak+Activate boat menu, save and load aboard and ashore, fast travel away while a boat drifts. Each boat
profile in `boats/` must build a plan (`[PS3HullPlan] active=true`) and pass the shore route once.
List anything that fails in PROGRESS.md before fixing it.

### 5.7 Boarding: the largest memory step on the console, and a hitch

Evidence (physical PS3, 5.34, pull `20261222-033220Z`; sequence numbers in `evidence/reports/console-logs.md`):

- Each of the first three boardings took 4.1-4.6 MiB of free kernel memory, and none of it came back on leaving
  the helm: 18.59 -> 4.27 MiB across three boardings in 19 seconds. The fourth took 1.2 MiB.
  5.32: 14.96 -> 10.34. 5.31, Watercraft only: 10.63 -> 2.13, then Lua allocations failed.
- Size-class census across one boarding: +4.10 MiB live in the 4-52 KiB classes (10,912-byte blocks +53,
  20,160 +26, 26,208 +18, 32,768 +13), plus 2.1-2.5 MiB in 17-23 buffers of 64 KiB or more.
- Every boarding logs `grid_complete` in `lua_sync`, a `map_capture`, and `allocation_recovered a=101460` in
  world rendering.
- `addAnimSource: can't find bone 'bip01 l toe0'` fires at each boarding in 5.34 (54 lines). In 5.31-5.33 it
  fired 676-1,010 times a session, at actor creation.
- Boarding frames: 132-278 ms of boat "motion" with 0 rays (1.5-6.6 ms in 5.31/5.32). RPCS3 5.35: 104-128 ms.
- 5.34 loads about 6 MiB lighter than 5.31/5.32 from the same save.

Reading: 5.34 moved a cost from load time to boarding time, and there it repeats. Suspects, in order:

1. **Deferred animation clips** (`splitscreen/perf/lab/strand534/README.md`, `lab/launch534/deferred.py`, game
   member 2, unit `splitscreen-animation-strand534-a`). Since 5.34 an actor registers only a small root-track
   file per Watercraft clip set. The full KF (third person 1.76 MB of files, first person 1.81 MB, beast
   0.66 MB; about 95,000 keys and 280 controllers a set) is read and decoded at the first `play`, on the frame
   the rower sits down. Codex's README lists first board, repeat boarding, camera switches, save/reload,
   first-use stalls and peak allocation as still to be measured, and warns that scene rebuilds can repeat the
   first-use work. The 10-33 KiB blocks in the census look like key arrays.
   Settle with the census: is a decoded clip kept once per file, or once per actor and per boarding? Does a
   rebuilt player animation (view change, boarding again) load it again while the old copy stays referenced?
   Do the first-person and third-person sets decode twice although the files are byte-identical under two
   paths? (strand534 already carries the content-hash table that could make them one.)
2. **The boarding teleport.** `global.lua` places the player with `teleport`. For the player that is
   `World::changeToCell`, and the port's scene then runs its arrival path (`grid_complete`, local map capture,
   sweeps) although the grid has not changed. Find what that path allocates, and whether a teleport inside the
   current grid can skip it (scene unit; memory notes `ps3-streaming-pace`, `ps3-door-arrival-fall`,
   `ps3-v476-door-freeze`).
3. **The oar track reader** (`core.ps3Rowing`, `rowing-kf.lua`, `oar-motion.lua`): what it reads at boarding,
   and whether the file bytes are freed or kept and read again next time. The 17-23 large buffers per boarding
   fit a file being read in pieces.
4. Crew and passenger actors and their scripts created at boarding (`crew.lua`, `passenger.lua`).

Method: emulator, both mods, the dock at Sadrith Mora (cell 17,4). Board, leave, board again, five times, with a
view change in between. Read `slab_classes`, `large_buffers` and kernel free before and after each step; the
lines are already in the session log and `claude/v536/tools/console-logs/slab.py` diffs them. Attribute the
growth to code with the allocator's owner sampling (memory note `ps3-soak-harness`, tools classes and owners).

Targets: the first boarding of a pose costs under 1.5 MiB and no frame over 50 ms (do the read at a loading
moment or spread it over frames); every later boarding costs 0 bytes and no hitch; 50 board/leave cycles are
flat. Stop logging the toe-bone warning per boarding (the clips have no toe tracks).

---
## 6. Inventory Extender Redone and UI Toolkit

Shipped scripts: `inventory-redone/content/scripts/` in the staged payload: `inventoryextenderredone/` (43 files,
502 KB), `uitoolkit/` (58 files, 395 KB), `inventoryextender/` (2 files, save import). Declarations:
`inventoryextenderredone.omwscripts`, `uitoolkit.omwscripts`. Native side: game member 56
(windowmanagerimp.cpp), member 183 (`core.ps3Inventory`, `core.ps3InventoryClaim`), components 437
(OsgMyGuiBridge.cpp) and RSX member 4 for the 5.35 vertex bridge.

### 6.1 Evidence

RPCS3 (Codex's records; heap is first sample / peak, MiB):

| Mods | Heap | Least kernel free |
|---|---|---|
| off | 41.77 / 75.37 | 47.3 |
| inventory only (shorter 2D run) | 46.80 / 91.80 | |
| both, 5.31-5.33 | 50.86 / 101.96 | about 20 |
| both, 5.34-5.35 | 95.45 peak | 26.3-26.5 |

- Lua heap with both mods: 15,299 KiB at the first sweep, 11,846 KiB at sweep 120. Nobody recorded a mods-off
  Lua baseline.
- Lua sync 3.72 -> 4.48 ms with both mods on foot.

Physical PS3, 5.34, both mods (pull `20261222-033220Z`):

- Two failed allocations while playing on: 259,896 bytes in `OsgMyGuiBridge::ensureGeometry` (4,998 vertices of
  52 bytes: the item window's text batch) and a 65,537-byte `std::string` in `lua_sync`.
- At both: arena 115,240,960, used 109,551,888, 3,153,424 free inside the arena, kernel free 1,531,904. A 64 KiB
  request failed with 3 MiB nominally free: the heap was fragmented as well as full.
- The failures and the final stop followed the same sequence: boardings had taken kernel free down to 4-9 MiB
  (5.7), then the inventory was opened at the helm. At the end the Move pointer was dragging the scroll bar; the
  last memory event is a 260,832-byte request (5,016 UI vertices) served as a last resort with 3.27 MiB of
  kernel free. No failed allocation, Lua error or watchdog line follows. The log just ends (log lines are
  dropped below about 4.1 MiB of kernel free), so a crash, a hang and a sub-1-FPS thrash all fit.
- What one open costs: in 5.31 the first open took kernel free from 23.96 to 15.15 MiB. In 5.34 an open added
  6.32 MiB live and 33,615 objects across the small size classes plus 2.5 MiB of large buffers; a later open
  while coasting took 3.6 MiB and gave it back on close. The stock inventory without mods takes 1.1-4.3 MiB.
- Frame cost while the window is open (game paused): Lua sync 4.12 ms idle (stock inventory 0.59), 8.29 ms in
  use with worst frames of 213-374 ms, 20.37 ms when opened at the helm.
- With the windows closed and no boat near, the two mods cost 0.3-0.5 ms a frame and no measurable FPS.
- 5.31 logged six `player.lua onFrame failed. Lua error: Object is not available` errors, from
  `getCategoryDisabledLookup` (toolkit `inventory.lua:611`), with the window open in Balmora: an item reference
  used after it stopped being valid.

5.35 changed this area and has no console run: `bridge535` (UI vertices converted in 32-vertex tiles straight
into RSX memory; opt-out `bridge535-original`) and `bag535` (live rows bounded to the visible ones plus a few).
In the emulator the bound was exercised with 26 items only; the 240-item case ran in a host fixture.

### 6.2 Where the memory goes (code reading; sizes are estimates unless marked measured)

| Cause | Size | Basis |
|---|---|---|
| Module code loaded once per script that requires it | 2-3.5 MiB of Lua heap + 0.6-0.9 MiB of bytecode cache | The 13 persistent scripts make 189 module loads (1,534,186 bytes of source) from 99 files (888,508 bytes): about 40 % duplication. UI Toolkit loads twice in full (MENU and PLAYER). `layout_measure.lua` and UI Toolkit `helpers.lua` load 7 times. |
| Start-up garbage that the arena never gives back | about 3.5 MiB | measured drop 15.3 -> 11.8 MiB of Lua heap; the console arena does not shrink |
| A script instance on every container (and every harvestable plant) | 3-6 MiB in a town grid, and it grows with cells visited | `CONTAINER: container.lua`; each instance has its own environment, package table and native object with 17 handler lists; the native shell stays on the reference after the Lua part unloads. Codex's trial of transient scripts saw under 1 MiB, so this may be high. Never counted. |
| Localisation bundles (three contexts, ~350 messages) | 0.5-1 MiB | estimate |
| Prison interiors opened at init | 0.50 MiB and 7 resident cells | measured by Codex |
| Settings pages (3 pages, 10 groups, ~72 settings) | unknown | several MiB if any page is built eagerly; see memory note `ps3-settings-page-retention` |

The sized parts add up to 10-17 MiB of the 17-23 MiB. The split is not proven; step 1 below settles it.

Likely owner of the 65,537-byte string (inference, not proven): `layout_measure.lua` reads the UI font file whole
(`vfs` `readFile` in `mwlua/vfsbindings.cpp` copies through a string stream that doubles; a 33,140-byte
`MysticCards.ttf` ends in a 65,537-byte request), once per sandbox, on the first text measurement. If the console
uses imported Morrowind fonts this does not fit; check which font file it loads.

### 6.3 Work, in order

1. **Measure before cutting.** The engine already has the hooks: `LuaState::getTotalMemoryUsage()` (the
   "Lua UsedMemory" stat), `ScriptsContainer::getInstanceCount()`, and per-script attribution with
   `lua profiler = true` and `log memory usage = true`. Log total Lua memory and script instance counts after
   MENU start, after load, after the first scene and every N sweeps, with mods off, inventory only, Watercraft
   only and both. That gives the missing baseline, the real split and the container instance count.
2. **Console-safety audit of `bridge535` before it ships again.** It writes vertices straight into RSX memory
   from PPU code and has only ever run in the emulator, which does not reproduce the console's hang on misaligned
   or wrong-width accesses to video memory (memory notes `ps3-rsx-load-rules`, `ps3-particle-align-freeze`).
   Disassemble the member; every store into the RSX pointer must be an aligned store of the natural width, and
   there must be no load from video memory at all. If that cannot be shown, ship `bridge535-original` as the
   default and say so. The 5.34 freeze ended in a Rendering `gpu_work` record: read the render trace of that pull
   (memory note `ps3-render-trace`) to see whether the UI path was the last draw.
3. **Prototype sharing in the engine (7.2).** Removes the duplicated module code for every mod at once.
4. **Stop attaching a script to every container.** `container.lua` only plays a close animation and reports the
   evidence chest going inactive; `global.lua` already updates evidence-chest memory when the UI mode changes.
   Do it from the global script (attach on demand for the one container being closed, or use an event to an
   existing script). Check save/load, the evidence chest, and that cell parking still parks those cells
   (memory note `ps3-cell-parking-v6`; Codex's `refresh/mods/inventory/cost/transient.py` and its README warning).
5. **Fix the whole-file read** in `readFile` (size the string from the file length) so no mod pays double for a
   read; then either cache the font metrics once for all sandboxes or bake a metrics table.
6. **Load modules on first use**: `layout_measure`, tooltip builders, barter, pickpocket, companion, persistent
   corpses, prison markers, the five modes. Stop MENU `toolkit.lua` loading `item_grid`, `item_list` and
   `column_item`, which settings pages never use.
7. **Rows.** Reuse row elements when scrolling (`item_list.lua` has an unused `_pool`); build either the list or
   the grid on open, not both; stop creating a table and 17 closures per item on every refresh
   (`inventory.lua` `createData`).
8. **Collect when the last window closes** (scripts cannot call `collectgarbage`; add a small binding or do it in
   the engine when the UI mode returns to none).
9. **Texture descriptors**: `ui.texture{}` call sites that bypass the cache leak ~100 bytes a call until the next
   game load (`tooltips/builders.lua`, `draganddrop.lua`, `categoryfilter.lua`, `mode.lua`, `popups.lua`).
10. **Tooltip layout** runs every frame while a tooltip shows (`tooltips/player.lua`): lay out on change only.
11. **Settings pages**: confirm the shipped `omw/settings/menu.lua` builds a page only when it is opened and that
    opening and leaving the mod's three pages gives the memory back.
12. **In-game test with a full pack.** Make a test save with 240 or more items. In the emulator: list and grid,
    scroll end to end with the stick and by dragging the scroll bar with the pointer, every tab, barter,
    container, companion, pinned windows, travel then reopen, and open it at the helm of a boat. Watch
    allocation failures, the largest single allocation, the UI vertex batch and the Lua heap.
13. **Invalid item references.** Guard `getCategoryDisabledLookup` (toolkit `inventory.lua:611`) and the other
    filters against items that stopped being valid while the window was open (six errors on the console in
    5.31); each error is a lost frame of the window's update.
14. **The 213-374 ms frames while the window is in use.** Find which action they belong to (tab change, sort,
    refresh after a transfer) with the emulator and spread or cut the work. Target in 6.4.

Prisons stay as they are (0.5 MiB; Codex rejected deferring them for behaviour reasons) unless the budget in 7.1
still fails.

### 6.4 Targets

- Emulator, same script: least kernel free with both mods within 6 MiB of mods off (5.35: 21 MiB apart).
- Lua heap after load with both mods no more than 4 MiB above the mods-off baseline from step 1.
- Opening a 240-item inventory: no single allocation over 64 KiB from Lua or UI code, no failure, and the Lua
  heap back within 0.5 MiB after closing. 200 open/close cycles flat.
- Window open and idle: Lua sync within 1 ms of the stock inventory. In use: no frame over 50 ms.
- Windows closed: no per-frame allocation; the mods' share of Lua sync under 0.3 ms.
- Console (owner's run): 30 minutes with both mods, kernel free never under the 9 MiB scenery floor, scrolling a
  full pack without a stall.

---

## 7. Memory and leaks

### 7.1 The budget

- Free kernel memory + heap arena + large-buffer pool = 148.5 MiB on every console sample (5.34). The pool keeps
  no idle pages, so every MiB of arena or large buffer comes straight out of free kernel memory.
- **On the console the arena does not shrink.** In the 5.34 session, used memory fell 24 MiB after its peak and
  the arena gave back 1.5 MiB; 22.3 MiB sat free inside slab runs (108.12 backed, 85.83 live) and kernel free
  never rose above 9 MiB again. So every short peak (a boarding, an inventory open, a load, a burst of garbage)
  lowers free memory for the rest of the session. Cutting peaks, and making a repeated action reuse what it took
  the first time, matters more than cutting steady use. Do not answer this with another allocator change (4.1).
- Scenery is admitted only while kernel free memory stays above about 9 MiB (memory notes `ps3-memory-findings`,
  `ps3-make-room-v48`). Below that, scenery arrives late; near 1-2 MiB allocations fail and the console stalls.
- Physical PS3 without the mods: 5.19 lowest 14.6 MiB, median 35.4 over 8 minutes; 5.28 lowest 14.02 MiB in a
  61-minute session, both with the stock inventory open. So the game alone has about 5 MiB above the floor at
  its worst moment.
- Physical PS3 with both mods, 5.34: title +2 MiB used; after load about the same as Watercraft alone; at the
  Sadrith Mora dock before any boat 18.4-19.4 MiB free against 20.2-23.8 without mods; three boardings took it
  to 4.3; an inventory open at the helm took it to 1.3 and two allocations failed. Lowest in earlier builds:
  2.1 MiB (5.31, Watercraft only), 2.09 MiB (5.32). Details in 7.5.
- RPCS3 short runs sit about 30 MiB higher than the console for the same build (47 MiB against 14 MiB without
  mods), because they are short and visit few cells. An emulator "least kernel" number is only good for
  differences between two runs of the same script.
- What the mods add in RPCS3 (peak heap): Watercraft about 3 MiB, inventory + UI Toolkit about 17 MiB in 5.34
  (23 before the 5.34 animation change).

**Target:** with both mods on, a 2-hour console session never goes under 9 MiB and logs no allocation failure.
Where the room has to come from, by the 5.34 console numbers: boardings (14 MiB lost in three; target under
1.5 MiB once, section 5.7), the inventory window (6-9 MiB at an open; target under 4 MiB, all of it reused by
the next open, 6.3), the mods' steady cost (2-4 MiB; 6.3 and 7.2), and 3-5 MiB of base memory for long sessions,
where the game alone already reaches 14 MiB (7.3).

### 7.2 Lua runtime (helps every Lua mod: these two, AURA, Weather Sounds+, NPC Schedule, MorrowRead)

Read `components/lua/luastate.cpp` (`runInNewSandbox`, `loadScriptAndCache`, `requireGen`) and
`apps/openmw/mwlua/luamanagerimp.cpp` in the port's real source for those members.

1. **Count first.** Log, per script path, the bytecode size and how many times it was loaded; log total Lua
   memory and instance counts at the points in 6.3 step 1. The helper scripts in
   `claude/v536/tools/inventory-modules/` (`closure.py`, `reqgraph.py`) compute the static module closure and
   duplication per entry script from a staged payload.
2. **Share function prototypes between sandboxes.** Today every script instance gets a private copy of the code
   of every module it requires: `requireGen` keeps `loaded` per sandbox, and `loadScriptAndCache` reloads the
   cached bytecode into fresh prototypes each time. Keep one loaded closure per path as a template and give each
   sandbox a new closure over the same prototype with its own `_ENV` upvalue (a main chunk has exactly that one
   upvalue; Lua 5.4 prototypes are immutable and have no closure cache). That needs one small function added to
   the Lua library (new `LClosure`, same `p`, fresh upvalue) and a change to `loadScriptAndCache`. Module state
   stays per sandbox, so scripts behave the same. The bytecode cache (`mCompiledScripts`, a second copy of every
   script as a string) then has no use and goes too. Kill switch `lua-share-off`.
   Check: every script still loads and runs, error messages keep file and line, the count from step 1 shows one
   prototype set per path, and saves load.
3. **Collector pacing.** The engine only calls `lua_gc(LUA_GCSTEP, 100)` per frame on top of Lua's defaults
   (pause 200 %). The Lua heap swung 15.3 -> 11.8 MiB and 15.7 -> 10.7 MiB in the records, and on the console the
   arena never gives that swing back. Measure peak against live (full collect) per minute, then try a tighter
   pause (150, 125, 110) and step multiplier with `LUA_GCINC`; consider a full collect when a menu closes and
   after a load. Judge by peak Lua heap and by `lua_start`/`lua_finish` time. Kill switch or settings key.
4. **Per-instance overhead.** `runInNewSandbox` runs every package loader and fills a `loaded` table for every
   instance. For per-object scripts (containers, crew, passengers) that is most of the instance. Resolve packages
   lazily. Only worth it if step 1 shows many instances after 6.3 step 4.
5. If step 2 is not done: move the bytecode cache strings to the cold store in video memory (memory note
   `ps3-v490-cold-store`; byte copies only), or strip debug info from the cached copy (loses line numbers in
   traces; switch).

### 7.3 Base memory (each needs a check against the current map file, not the old estimates)

| Candidate | Size | State |
|---|---|---|
| `.opd` descriptor compaction (Codex 5.29) | +1.25 MiB at boot, measured | relink on 5.35; the "slower" result was two emulator pairs |
| UI packet prefix (Codex `prefix`) | +1.0 MiB at boot, measured | needs a large-menu test of the compact tail |
| OSG serializers `.text` | 1.57 MiB est. | check nothing reaches it; 5.04 already stubbed some unused archives |
| sqlite + Recast/navmesh (navigator off) | 0.83 + 0.53 MiB est. | same check |
| Tes3mp RecordDependencyQueue `.rodata` | 0.94 MiB est. | same check |
| OpenAL bsinc tables `.bss` | 0.45 MiB est. | same check |
| Bullet default pools, stats fonts, ICU message patterns, BSA name buffers | ~1.0, 0.62, ~1.0, 0.76 MiB est. | small heap items |

Do not retry: allocator slack, structured data in video memory, animation keys, rebuilding the Lua bindings for
size (4.1). Scanout sharing (`ring`) saves video memory only, which is not short.

Fragmentation: at the 5.34 failure 3.15 MiB was free inside the arena and a 64 KiB request still failed. After
7.2, take a size-class census of Lua-owned blocks (memory note `ps3-slab-allocator`, soak tools
classes/owners). A separate arena for the Lua allocator (`lua_newstate` hook) is an option only if the census
shows Lua blocks pinning chunks; it is close to the allocator work that failed five times, so measure first.

### 7.4 Leaks

Closed already: particle survivors (5.15), detached-thread stacks, the load ratchet (4.83), settings pages.
To find with the mods on (emulator, then the owner's long session):

- 2-hour soak with both mods (`run_soak.py`): arena and lowest kernel per half hour against the 5.16 and 5.25
  soaks (lowest kernel 39.2 MiB, 53.4 MiB at 2 h without mods).
- Cycles: inventory open/close x200; board/leave x50; walk a loop of cells with many containers x10; save/load
  x20. Lua heap, script instance count, arena and size-class counts must be flat after the first cycle.
- Known suspects: memory taken at every boarding and never returned (5.7, the largest); the native script shell
  left on every container reference ever seen (6.2); `ui.texture{}` descriptors freed only on game load
  (6.3 step 9); pinned inventory windows that keep every row.

### 7.5 Console log details

Full report with log sequence numbers: `claude/v536/evidence/reports/console-logs.md`. The scripts that produced
it: `claude/v536/tools/console-logs/`. Pulls are under `openmw-ps3/reports/hardware/frame-targets/`:

| Pull | Build | Mods | Lowest kernel free, and what was happening |
|---|---|---|---|
| `20261222-033220Z` | 5.34 | both | 1.34 MiB: inventory opened at the helm, 11 s after the third boarding |
| `20261222-003523Z` | 5.32 | both | 2.09 MiB: 15 s after the first boarding; an 83-byte Lua allocation failed |
| `20261222-001315Z` | 5.31 | both | 7.15 MiB: inventory open in Balmora (full session log is `openmw-ps3-session.previous.log` in the 5.32 pull) |
| `20261221-234930Z` | 5.31 | Watercraft | 2.13 MiB: 5 s after boarding; Lua allocations of 1,048,577 and 524,313 bytes failed |
| `20261221-210125Z` | 5.28 | none | 14.02 MiB: stock inventory open |
| `20261221-030350Z` | 5.19 | none | 14.59 MiB: stock inventory open |

- Session-log lines to read memory from: `event=slab_heap ... detail=backed,live,runs,libc_arena`,
  `event=slab_classes ... detail=16:42663/19,32:161089/79,...` (size:live objects/runs),
  `event=large_buffers ... detail=live,idle,allocations,reuses`, and the `heartbeat` lines (kernel, arena, used).
- The 5.34 arena: 42.6 MiB at the title, 92.6 after load, 101.5 at the dock, 109.3 after three boardings, 110.65
  at its peak. Used peaked at 104.79 and was 80-81 two minutes later; the arena stayed at 109.65.
- The Lua heap is not what grows while piloting: it fell from 13.7 to 9.2 MiB during the 5.34 session. Its peak
  is at load.
- Video memory is not the limit (largest free block 45 MiB at the time).
- The 1,048,577- and 524,313-byte Lua allocations that failed in 5.31 came five seconds after boarding, and the
  log then has `Oar water contacts disabled ... rowing-kf.lua:7: Incomplete KF`: a script was reading a whole KF
  file into a Lua string. Later builds appear to read the oar tracks by index (`rowing-kf.lua`,
  `core.ps3Rowing`). Confirm that nothing in 5.35 reads a KF, font or other large file whole (the same pattern as
  the 65,537-byte string in 6.2), and that no single Lua allocation in either mod exceeds 64 KiB.
- Not known from the logs: what the main thread was doing when 5.34 stopped; which code owns the memory taken at
  a boarding; the Lua heap per mod or without mods; Watercraft's cost at load against no mods (no pull has the
  same save without mods).
- No pull exists for 5.35, and none for 5.34 without mods.

---

## 8. Frame rate

Where the console stands without the mods (memory note `ps3-cpu-30fps`, `claude/HANDOVER-2026-12-20.md` 1.4,
Codex `outputs/OpenMW-Performance-Lab/Console-5.28.md`): frame packing 1080p24 Adaptive runs 20-22 FPS against a
24 cap, CPU-bound with the GPU half idle. Rendering is 31.5 ms of the frame (world callback 12.6, frame begin
6.1, flip wait 5.9). In the slow stretches of the 5.28 session, emits per sample went 25 -> 100, emit time
5.45 -> 16.47 ms, resource submissions reached 100 a frame and the world callback 21.7 ms.

"Highest sustained FPS in any setting" has no finish line. The order below is by console evidence. Every item
goes in behind a switch file; it becomes default only if the output is identical and its counters improve; FPS
claims wait for the owner's pull.

| # | Item | Why | Start from |
|---|---|---|---|
| F-0 | Stop shipping `ordinary-census` (or sample it) | it forces the scene timers on every frame, cancelling the 5.26 sampling (est. 0.2-0.3 ms a frame in towns on the console) and adds its own bookkeeping | package config; document how to turn it back on for a census pull |
| F-1 | The mods' own frame cost | console: piloting adds about 50 ms a frame (9.83 FPS against 21.8 coasting); inventory window 4-8 ms of Lua sync with 213-374 ms worst frames; boarding frames 132-278 ms; on foot only 0.3-0.5 ms | sections 5 and 6 |
| F-2 | Slow stretches: emit cost | 5.45 -> 16.47 ms on the console | Codex `emit` (host-identical, never built); `late531` follow-up: count first whether head meshes block body-packet reuse for near actors |
| F-3 | Per-NPC cost in towns | up to ~1.1 ms per NPC per frame on the console (`ORDINARY_TOP`) | Codex `bones535`, `stride535`; Claude v528 actor-part cull (never built; applies as text to the 5.35 backend); lower pose rate for mid-distance NPCs |
| F-4 | Terrain | 43 merged layers a frame could be skipped (console counter) | Codex `terrain535`, `scene531` |
| F-5 | Resident vertex programs | 16.7k FIFO words / 36 loads a frame | already in 5.35, off: run the A/B with `vp-resident-on` in 2D, over-under and frame packing |
| F-6 | Late frames in frame packing | one frame in six is late; sweep 19 ms per late frame | spread sweep and reclaim work (scene unit); `LATE_PHASES` from a long console session (`claude/v516/tools/late_phases.py`) |
| F-7 | Move log gaps | ~2 ms gaps around six log events with Move hardware | Codex `defer534` (host only); log queueing, no GEM call; the owner tests it with a switch |
| F-8 | Small items | each under 0.5 % | Codex `icons`, `water` objects are built; batch them |
| F-9 | Per-draw constants | 10k words / 1,179 calls a frame | skip unchanged constants with a per-eye shadow copy. Not Codex's `material` batching, which was slower |
| F-10 | Every setting | no recent console numbers for 2D, side-by-side or 720p | a console round by the owner: 5 minutes in Balmora per mode, Adaptive off and on; also checks the HUD fix outside frame packing |
| F-11 | GPU side | only once the CPU stops being the limit | Zcull, Adaptive levels, cheaper terrain fragment programs |

Do not rebuild the rejected items in 4.1.

---

## 9. How to measure

- One RPCS3 at a time. Take `claude/rpcs3.lock` (`tools/claude_locked.py`, memory note
  `ps3-two-session-coordination`) or go through `splitscreen/build_slot.py`, which shares the same quiet-host lock.
  No WSL build or link and no wide disk search while a timing run is in flight.
- Compare a change on ONE link with a switch file, in ABBA order, at least two pairs. Report per-phase
  milliseconds and counters. A difference under 5 % in emulator FPS is "no result", not a win or a loss.
- Prefer counters to FPS: rays and native calls per frame, `lua_sync` / `lua_start` / `lua_finish`, Lua heap KiB,
  lowest kernel free, arena, allocation failures, draws and FIFO words per frame, microseconds per unit of work.
- Memory: the same script with both mods on, Watercraft only, inventory only, both off. Long runs with
  `claude/soak/run_soak.py` (memory note `ps3-soak-harness`).
- Display profiles: every change that touches drawing is checked in 720p 2D, 1080p 2D, over-under, side-by-side
  and frame packing (memory note `ps3-video-modes`), by screenshot and by the mismatch counters
  (`LEFT_COPY`, `REPLAY`).
- Console numbers come only from the owner's sessions. Pull logs only when the owner says a session is ready
  (`python -B claude/pull/wait_and_pull.py`, memory note `ps3-waiting-log-pull`). A pull reads; never push.
- Reproduce before changing: rebuild the 5.35 link from its receipt and confirm the EBOOT hash
  (dab5440b2fa26532b2f81211f6b5eba102f2c873eb3b9b13f3ce0d70ff94207a) before the first new unit, so every later
  difference is yours.

---

## 10. Order of work

1. **Set up.** Create your resume timer and registry entry (section 12) before anything else. Read both
   handovers, this plan, the four reports and the memory notes it names. Stage the 5.35 mod payload. Reproduce
   the 5.35 link. Write the first PROGRESS entry.
2. **Measure in one emulator session what the plan still guesses at**: boat stage 0 (5.3), the boarding census
   (5.7), Lua memory and script instance counts with mods off, each alone and both (6.3 step 1). Numbers into
   PROGRESS. If a number contradicts this plan, add a note under section 13 and follow the number.
3. **Boat stage 1** (5.3) with verify mode, then the ride and shore routes.
4. **Boarding** (5.7). On the console this is what took memory to the floor; it ranks with the collision work.
5. **Boat camera and controls** (5.4) and the function list (5.6).
6. **Inventory** (section 6), in the order given there.
7. **Lua memory** (7.2): prototype sharing, then collector pacing.
8. **Boat stage 2** if 5.5 is not met after step 3.
9. **Build 5.36**: 5.35 plus steps 3-8, plus only those candidates from 4.2 and section 8 that passed section 9
   (F-0 is free: decide it here). Check every display profile. Package (section 11). Hand it over and stop
   touching the emulator until the owner has it. Then run the soak.
10. **While the owner tests**: section 7.3 (base memory) and section 8 (frame rate) for 5.37, one item at a
    time, each with its switch file.
11. **After each owner session**: read the pull, write what it shows into PROGRESS (console class), fix, repeat.

If a step stalls for more than a working session without a result, write down what is known, move to the next
step, and come back: the owner needs a 5.36 that is better on every count more than a perfect answer on one.

Stop and ask the owner (set `waiting_for_user`) when: a change would alter how the game looks or plays without a
switch; a stage 3 boat change is the only way to a target; anything needs the console; a package is ready.
Do not stop for ordinary build errors, failing runs or missing tools: diagnose and continue.

---

## 11. Release 5.36

- One package for everything: `outputs/OpenMW-5.36/` (or the owner's name for it), version 05.36, built with the
  5.35 packaging path (`splitscreen/package.py`; it asserts the scene receipt name, so update that assertion if
  the scene unit changes). Keep EBOOT, `eh-tables.bin` and data together. PIC1 must be the owner's picture
  (accddfd6; memory note `ps3-pic1-artwork`).
- Ship with: README (what changed, in plain words), Tests (evidence by class), SHA256SUMS, the switch-file list
  with what each does, and the source zip as Codex did.
- New switch files in 5.36 (names are suggestions): `hull-scope-off`, `hull-verify`, `helm-look-original`, plus
  one per inventory or Lua memory change that is not provably identical.
- Both mods stay optional, as now (find out how 5.35 switches them on and document it).

Owner's console checklist to put in the README (short, in this order):

1. Install over the current version. Start a save with both mods on.
2. Boat, DualShock 3: board the gondola, row in open water for a minute, turn hard, cruise. Right stick looks
   around in each of the three views; the view button changes view; hold it to recentre.
3. Boat at land: scrape along a dock, run onto a beach, back out, turn in a harbour. It should stay smooth.
4. Boat, Move (and Dual Move if used): wand look in each view, view button, motion rowing.
5. Inventory: open with a full pack, scroll to the bottom and back, change tabs, open a container and a merchant,
   travel and open it again.
6. Play 30 minutes or more with both mods on, then say the session is ready to pull.

---

## 12. Picking back up after a usage limit

The owner asked that this work resume by itself when a usage limit stops it.

- Registry: `claude/v536/RESUME.json`. Your entry has role `opus-work`. Set its `status` to `working` at the start
  of every turn, and to `waiting_for_user`, `waiting_for_session` or `done` before you end a turn on purpose.
  Update `updated` and `resume_note` (one line: the step you are on and the next action) when the step changes.
  Edit only your own entry.
- In-chat timer: at the start of your first turn create a recurring job with `CronCreate` (load it with
  ToolSearch `select:CronCreate,CronDelete,CronList`), cron `11,31,51 * * * *`, with this prompt:
  "Automatic resume check (owner's request, 2026-12-21). Read `H:\OpenMW PS3\claude\v536\RESUME.json`, entry role
  opus-work. If its status is working, the last turn was cut off: read `H:\OpenMW PS3\claude\v536\PROGRESS.md`
  (State now) and continue. Otherwise delete this job with CronDelete and answer in one line."
  The job fires only while the chat is idle, so it does nothing while you work. Delete it (`CronDelete`) when you
  end a turn on purpose, and create it again at the start of the next turn. It lives only in the chat's process.
- Backstop: the app's scheduled task `resume-openmw-ps3-chats` reads the registry every hour and sends a chat
  whose status is `working` but which sits idle or failed this message: "Automatic resume (the owner's standing
  request from 2026-12-21): your last turn appears to have been cut off...". That message is the owner's standing
  instruction. On it: read the registry and PROGRESS, then continue. If you were in fact finished or waiting for
  the owner, fix your status and stop.
- Long builds and emulator runs: start them as background tasks and write their output paths into PROGRESS before
  you wait, so a resumed turn can find them.

---

## 13. Notes added after 2026-12-21

All of 2026-12-22, by opus-work. Evidence and run names are in PROGRESS.md.

- **5.3 stage 0 was skipped.** The split of a ray's cost was not needed once the hull scope answered almost every ray
  without asking Bullet. `core.ps3HullStats()` counts what is left. The scope leaves out the boat's own chest and
  lantern, which 5.35 kept hitting in open water.
- **5.3, oar blades.** The oar maths is in the engine (`core.ps3OarRig`, `core.ps3OarMotion`) and gives the same bits as
  the script. This was not in the plan.
- **5.7, cause of the boarding memory.** Not one leak but three things: upstream's blend controllers keep every old
  skeleton alive at a view change; the port's `setViewMode` emptied every resource cache at each view change, entries
  in use included; and Codex's clips that bind on demand then found empty caches and loaded the key frames again. The
  zero-ray READY frames of 130-280 ms on the console are the same thing.
- **5.7, first boarding.** Key-frame files over 256 KB bypass the port's in-memory reader: four bytes per read, and the
  whole file once more for a checksum only meshes use. Fixed in the reader, for every animation file.
- **7.2, sharing is for every script file**, not only for classes of scripts. Multi-letter vector fields (`v.xyz`)
  filled 2 MiB of every Lua heap; they are now made on demand.
- **7.2, collector pacing is dropped.** Measured: it changes neither the peak nor the frame time enough to matter.
- **6.3, order of cost.** The engine's own layout code for script windows (each child laid out twice at every level)
  costs more than the mod's scripts. It is rewritten with the same results and a verify mode.
- **6.3 item 4 (scripts on containers) is not worth a change**: a few KiB each, nothing per frame.
- **6, "Object is not available".** Cell parking reads a cell's saved state again and registers the spent original of
  an item the player already carries. The registry now keeps the live one.
- **6, UI vertex memory.** MyGUI asks for 96 vertices per picture and 192 per text; the port allocated all of them.
- **8, F-0 needs a new switch name.** An update cannot delete `config/ordinary-census` on the console, so the scene now
  listens to `config/ordinary-census-on` instead.
- **9, emulator folder.** The game folder of the emulator used OpenMW's stock settings script, not the port's released
  one. Every emulator memory figure with mods from before run `look-535` is therefore too high, 5.35's own included.
- **9, contact sounds.** The boat's sounds carried a text tag, so they went through FFmpeg, which searched each for
  hidden MP3 data: 78-88 ms at the first contact. The tag is gone and the plain reader accepts tagged files.
- **General: units without a recorded compile can be rebuilt with proof.** Compile with the recorded flags of a
  neighbour in the same library; if the object equals the shipped member, the recipe is right.
- **6.3, a cost the plan did not list.** A game window that a script has switched off still ran its `onFrame`, so the
  game rebuilt its own item list, one widget per item, behind the mod's window after every change of the pack. The list
  now stays empty while its window is switched off (`config/hidden-lists-built` = as before).
- **5.3, boats beside boats.** The canoe's collision mesh has 3,150 triangles, seven times the largest other boat. The
  hull check now uses a box turned with the boat and tests triangles in groups of sixteen; before that a canoe beside
  another boat was the slowest case left.
- **5.6, companions and the navigation mesh.** The PS3 settings have `[Navigator] enable = false`, so
  `nearby.findPath` never succeeds and the mod's assisted landing places are always empty, in 5.35 as well. A companion
  gets ashore only by the game's own following.
- **8, F-3.** The limit of 64 refreshed meshes a frame is reached in towns on the console, but it does not explain why
  the 5.28 session lost the refresh for everybody near the player. Two things make any loss permanent: twelve refusals,
  however far apart, end it for a group until its person is built again, and one such group forces the person's other
  groups into the ordinary path. `claude/v536/pose/` has the counters that name the mesh.
- **8, F-6 (2026-12-22 10:20, opus-work).** "Sweep 19 ms per late frame" is not a measurement of a frame. The sampler behind
  `LATE_PHASES` and `SLOW_FRAME` looks every 2 ms and starts a new frame when it sees the phase `frame_begin`. On the console that
  phase is far shorter than 2 ms, so 98 of 100 frame starts are missed: 1,450 "frames" for the 78,590 of the 5.28 session. Each
  line sums up dozens of frames. Only the shares are usable; there the scene sweep has 0.9 % of the time, 0.4 ms a frame.
  First for 5.37: let the sampler count frames by a counter, then look at late frames again. `worst_frame_us` in the
  performance table and the mods' own `SLOW_FRAME` lines are exact and not affected.

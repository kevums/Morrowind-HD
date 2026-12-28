# People drawn from storage: why a crowd got slow, and what 5.36 changes

## How it works (5.10 to 5.35)

A person's meshes are recorded once by the renderer. From then on only the new pose is worked out (on the SPU) and written into the
buffers that the recording uses. The scene (member 233) asks each skinned mesh for "only your pose" during the cull; the skinning code
(component member 57) puts the mesh into a queue; the resource sink (component member 438) brings the queue to video memory at the
first draw of the frame. A person whose pose cannot be renewed is drawn the ordinary way, which costs the console about 80 to 240 us
for every mesh instead of about 15 to 20.

## What went wrong

* The queue had room for 64 meshes a frame. A person in armour has 8 to 12 of them. Beyond seven or eight people every further one was
  refused, always the same ones, because the order does not change.
* Twelve refusals gave a group up for good, until the person's list was built again (new clothes, new cell). So one look at a crowd
  could leave people on the slow path for the rest of the session (console, 5.28 session `20261221-210125Z`).
* While the graphics chip still reads a buffer, the new pose needs a second one. There was room for 256 of those. The console reached
  that in two sessions; the emulator's chip is never busy, so it never shows there (switch `pose-busy-test` imitates it).
* A group with more than 16 skinned pieces was never renewed at all, although the renderer can record groups of up to 48. Nine creature
  models have more than 16: pack guar, clannfear, scamp, kwama worker, kwama warrior, kwama queen, dremora, lich and the hunger
  (`creatures-1`). Up close each of them was drawn the ordinary way in every frame. The hunger has more than 48 and still is
  (`creatures-2`, `big-n1`).

## What changes (`edits.py`)

| File | Change |
| --- | --- |
| `riggeometry.cpp` (`skin`) | room for 256 meshes a frame, 256 remembered misses; a refusal says why |
| `OsgNativeResourceSink.cpp` (`sink`) | the same sizes, 512 second buffers (still at most 8 MiB), 2,048 remembered places |
| `scene.cpp` (`scene_counters`, `scene_reasons`) | counters `NEAR_WHY` beside `ACTOR_CULL` in the sweep file |
| `scene.cpp` (`scene_rules`) | a refusal that can pass does not count towards giving up (60 in a row do); a group given up gets another try after 1,200 frames; the sweep file names the groups concerned (`NEAR_NOT`) |
| `scene.cpp` (`scene_pieces`) | groups of up to 48 skinned pieces are renewed too |

Switches in `USRDIR/config`: `pose-queue-64` = the old rules (64 a frame, given up for good, 16 pieces). For tests only: `pose-queue-test` (12 a
frame), `near-names` (names also on the terminal, up to 400).

## Building (WSL, from the workspace)

```
python3 -B claude/v536/pose/build57.py claude-pose-skin-v536-b
python3 -B claude/v536/pose/build438.py claude-pose-sink-v536-b
python3 -B claude/v536/pose/build233.py claude-scene-v536-c scene_counters scene_reasons scene_rules scene_pieces
```

Link: `claude/v536/links/run_crowd3.sh` (`crowd536c`).

Each builder first reproduces the object that 5.35 shipped, byte for byte. Skin and sink share the size of the queue: link both or none.

## Result (RPCS3, one link, `muster`: 14 guards in full armour close by, twice 40 s in each run, order new-old-old-new)

| | new rules, two runs | `pose-queue-64`, two runs |
| --- | --- | --- |
| Whole frame, ms | 81.9 81.0, 83.7 84.0 | 109.5 108.8, 104.3 105.1 |
| Rendering, ms | 58.8 57.6, 60.2 59.4 | 90.8 88.0, 82.2 83.3 |
| Ordinary drawings per sampled frame | 4.1 4.1, 4.9 4.8 | 26.2 26.8, 25.3 25.8 |
| Meshes refused because the queue was full | 0 | 896 and 791 |
| Groups given up for good | 0 | 68 and 62 |
| The empty hall before and after, ms | 21.2 to 22.6 | 21.3 to 23.1 |

## Tools

* `near.py NAME | live | FILE`: people counters per 256 frames from a sweep file.
* `outfits.py` -> `outfits.json`: 391 people who wear every race, head, hair and piece of clothing of the three master files.
* Plans in `../run/plans.py`: `crowd`, `tour` (15 places with people), `parade` and `creatures` (all outfits in turn), `muster` (14 guards
  in full armour twice for 40 s). `../run/crowdcmp.py` compares runs of `muster`.

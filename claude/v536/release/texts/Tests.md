# 5.36 test evidence

**5.36 has not run on a console yet.** There are three kinds of evidence, and they are kept apart here:

* **Physical PS3:** only earlier versions. These numbers are what the work was aimed at.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC. It proves what the game does, how much memory it uses and that nothing breaks. Its frame times only compare with other emulator runs. It is much slower than a console at some things and faster at others, and it cannot show GPU load, the console's video memory rules, Move hardware or HDMI frame packing.
* **Host tests:** parts of the program and the mods' scripts, run on a PC outside the game against the original version.

## Physical PS3 running 5.34 and earlier

| 5.34, both mods | Frames per second | Waiting for scripts (ms a frame) | Rendering (ms a frame) |
| --- | ---: | ---: | ---: |
| On foot at the dock | 16.82 | 0.01 | 29.09 |
| At the helm, rowing | 9.83 | 42.77 | 24.93 |
| At the helm, coasting to a stop | 21.84 | 1.44 | 29.89 |

* Each of the first three boardings took 4.1 to 4.6 MiB of memory that never came back. Free memory fell from 18.6 to 4.3 MiB in 19 seconds, and to 1.3 MiB when the inventory was opened at the helm.
* Frames during boarding and view changes took 132 to 278 ms.
* The inventory window (5.31) took 4.1 ms of script time a frame when idle against 0.6 ms for the game's own, with single frames of 213 to 374 ms in use.
* The game failed to allocate 259,896 bytes for the window's drawing data and 65,537 bytes for a string.

## RPCS3 running 5.36

Three builds were tested, one after the other. The package holds the third.

1. The rowing comparison, the untouched inventory window and standing in Balmora ran on the first.
2. The second added the change for people and creatures. Boarding, the full pack, the crowds, the functions and five of the eight display settings ran on it.
3. The third differs from the second in one thread, which writes the log of late frames. The long loops, the checks with `hull-verify` and the rest ran on it.

[Test-results.json](Test-results.json) names the build of every run (`davit536a`, `crowd536c`, `count536a`; `tide535a` is 5.35 as released).

### Rowing (720p, both mods, the same route five times)

Time the boat's movement takes, in ms a frame: mean / 95 % of the frames are below / longest frame.

| Part of the route | 5.36, two runs | 5.36 with `hull-scope-off`, two runs | 5.35 as released |
| --- | --- | --- | --- |
| Sitting at the dock | 3.8 / 7.2 / 13 and 4.6 / 7.8 / 16 | 3.6 / 6.4 / 8 and 3.6 / 6.5 / 8 | 3.3 / 6.1 / 8 |
| Turning at the dock | 5.4 / 9.8 / 47 and 4.6 / 7.9 / 14 | 97.5 / 118.6 / 669 and 100.5 / 123.5 / 553 | 94.8 / 111.8 / 622 |
| Open water | 4.9 / 8.9 / 11 and 4.9 / 8.0 / 21 | 95.8 / 117.5 / 128 and 112.3 / 142.9 / 186 | 99.2 / 136.4 / 150 |
| Into a beach | 8.7 / 22.3 / 50 and 5.9 / 11.2 / 24 | 116.5 / 191.4 / 714 and 121.2 / 279.2 / 1191 | 106.6 / 167.4 / 685 |
| Along rocks | 4.9 / 11.9 / 29 and 5.1 / 10.2 / 43 | 103.8 / 187.3 / 983 and 109.4 / 192.8 / 973 | 99.8 / 167.5 / 851 |
| Turning against rocks | 3.9 / 6.5 / 15 and 4.0 / 7.3 / 12 | 128.8 / 356.4 / 1041 and 116.1 / 371.9 / 509 | 139.0 / 484.9 / 507 |
| Backing out | 3.6 / 6.6 / 14 and 3.2 / 5.8 / 11 | 35.0 / 61.1 / 86 and 32.7 / 55.0 / 80 | 34.5 / 54.0 / 63 |

* Rowing ran at 8.7 to 22.7 frames per second with 5.36, 5.1 to 15.4 with the switch and 5.0 to 12.1 with 5.35. Sitting still at the dock ran at 8.2 to 13.2 in all five.
* In open water the physics engine was asked for none of 68,410 rays in one stretch of 256 frames, at the beach for 1,096 of 156,971.
* **Every ray checked in the game:** with `hull-verify` the physics engine is asked for all rays, also for those the new test answers by itself, and the two answers are compared. Eight rounds along the shore with a shoal, a rock, turning and backing out made 2,757,640 rays. Not one of the skipped ones hit anything.
* The targets were under 2 ms in open water, under 5 ms near land, 95 % under 20 ms and no frame over 50 ms in contact. The emulator misses the first two and one of the 95 % values (22.3 ms). What is left is script work, and a console does that about three times as fast as the emulator by an estimate from earlier console logs. Only a console session can settle it.

### Boarding, changing the view, standing up (720p, both mods, five times in a row)

| | 5.36 | 5.35 as released |
| --- | --- | --- |
| Free system memory before the first boarding, MiB | 51.6 | 46.2 |
| Free after five boardings, MiB | 53.0 | 17.7 |
| Longest frame while boarding, ms (five times) | 162, 149, 161, 164, 132 | 816, 788, 804, 841, 727 |
| Longest frame while going through the three views, ms | 161, 154, 134, 150, 159 | 843, 857, 717, 727, 815 |
| Longest frame while standing up, ms | 127, 106, 129, 192, 165 | 595, 541, 511, 541, 521 |
| Average frame at the same place on foot, ms | 62 | 76 |

* A second pair of runs with two boardings shows the same: 151 to 197 ms against 602 to 828 ms, and 50.5 to 51.8 MiB free all the time against 45.2 falling to 36.1.
* The target was no memory lost and no frame over 50 ms. The first half is met. For the second the emulator is too slow: here an average frame on foot already takes 60 to 90 ms.

### The inventory window (720p, both mods, 263 items in the pack, two runs of each version)

Times in ms, the two runs beside each other. "Mean" is over all frames of that step.

| Action | 5.36 | 5.35 as released |
| --- | --- | --- |
| First opening, until it runs smoothly | 1735 and 1697 | 2839 and 3030 |
| Opening again | 1140 and 1026 | 3093 and 3292 |
| One change of category, average over 22 | 353 and 354 | 2138 and 2100 |
| Longest single frame during those | 338 and 334 | 2058 and 1987 |
| Scrolling the list row by row, mean | 43 and 41 | 137 and 129 |
| Jumping through the list page by page, mean | 91 and 83 | 261 and 239 |
| Moving the selection through the list, mean | 58 and 59 | 142 and 140 |
| Moving the selection through the grid, mean | 54 and 53 | 194 and 188 |
| Tooltip on the selected item, mean | 24 and 20 | 51 and 52 |
| Window open, nothing happening, mean | 20 and 19 | 21 and 23 |
| Most script memory in use, MiB | 9.7 and 10.1 | 14.9 and 15.7 |
| Least free system memory during the whole run, MiB | 45.0 and 45.0 | 30.2 and 29.2 |

* The target "no frame over 50 ms in use" is not met in the emulator with this very full pack: a change of category still has two frames of 100 to 340 ms. By the same estimate as above, expect 35 to 115 ms on a console.
* Window open and untouched, 5.36's window against the game's own: 2.4 against 1.9 ms of script time, whole frames 20 against 25 ms. The target was to stay within 1 ms of the game's own window.

The same button script on a virtual gamepad, 106 steps, was played on 5.35 and 5.36: open, browse, change categories, use, equip, mark as favourite, pick up, close, go through all tabs, take one item and part of a stack from a chest, switch sides, put something back, buy and sell at a merchant. After every step the scripts wrote down the state of the window. The states are the same but for the order of items that are equal in every sorted column, which 5.35 itself changes from run to run, and one press that 5.35 missed. 28 pictures look the same.

* **Where the buttons start:** in three starts of the game a chest and a merchant were opened twice each. The buttons started on the chest's side at the chest and on the player's side at the merchant every time.
* **A hundred times open and shut** with the 263 items: free system memory was 51.5 MiB before the first opening, 42.1 after ten, 44.7 after fifty, 46.3 after a hundred, and 48.1 eight seconds after the last one. It does not shrink from opening to opening. The scripts held 7.3 MiB at the end.

### A crowd (720p, 14 guards in full armour close by, four runs in the order new, old, old, new)

| | 5.36 | 5.36 with `pose-queue-64` (5.35's limits) |
| --- | --- | --- |
| Whole frame, ms | 81.9, 81.0, 83.7, 84.0 | 109.5, 108.8, 104.3, 105.1 |
| Rendering, ms | 58.8, 57.6, 60.2, 59.4 | 90.8, 88.0, 82.2, 83.3 |
| Body parts turned away because there was no room | 0 | 896 and 791 a run |
| Groups of parts left on the slow way for good | 0 | 68 and 62 a run |
| The same hall without the guards, ms | 21.2 to 22.6 | 21.3 to 23.1 |

* The console logs of 5.28 to 5.34 show the same refusals in every session (25 to 179 in 256 frames), mostly where several people come near.
* In a 58-minute console session with 5.28 (frame packing, no mods) 82 % of the frames were on time. In the slowest stretches 3.6 people a frame were on the slow way, and drawing pieces that are not stored took 15 ms a frame. Elsewhere it was fewer than one person and under 6 ms.
* A test switch left room for 12 body parts instead of 256, to force refusals. 36 groups were left on the slow way. After 1,200 frames all 36 got another try, and those with room kept the quick way.
* The console this package is for still has four switch files from an earlier version (`spu-skin`, `spu-replay`, `spu-async`, `spu-pack`). With them the PS3's helper processors (SPUs) do part of this work, and the change gives them more of it than before. So the guards and six creatures were played three more times with the switches set:
  * With the comparing switch: 130,665 meshes were written by both processors, and none was different.
  * As on the console, in 720p 3D over-under: 168,477 jobs and none failed. The pictures are right in both eyes. 1,869 copied draws of the right eye and 3,255 of the left were compared with fresh ones, and none was different.
  * The same with a graphics chip that is never done with the last frame: 5,498 meshes went to a second buffer, no job failed, the pictures are right, and 2,544 and 2,525 compared copies showed no difference.
* All 391 people who between them wear every race, head, hair and piece of clothing in the game walked past in groups of twelve: nobody was left on the slow way.
* All 89 kinds of creature did the same, six at a time. Only the hunger still uses the slow way up close, because it has more parts than the renderer can store. Before, nine kinds did. In the first run one kind of the last group could not be loaded, because so many kinds in 75 seconds had filled the memory. A second run with the last two groups alone loaded them all.
* Pictures of twelve large creatures with 5.36's limits and with 5.35's look the same.

### Memory (720p)

Free system memory while standing in Balmora after loading a save, nothing touched, in MiB:

| | Mods off | Both mods on | The mods take |
| --- | ---: | ---: | ---: |
| 5.36 | 61.4 | 55.3 | 6.1 |
| 5.35 as released | 59.4 | 49.5 | 9.8 |

The targets were 6 MiB and, for the scripts alone, 4 MiB. Both are missed by a hair: 6.1 and 4.0 (3.46 MiB of live script objects with the mods off, 7.47 with both on). The program of this package, with the mod files exactly as packaged and no test scripts, gave 54.7 MiB with both mods on (one run).

**Repeating things.** Free system memory at the same place before, during and after, both mods on, in MiB:

| What was repeated | Times | Before | Least | At the end |
| --- | ---: | ---: | ---: | ---: |
| Opening and closing the inventory, 263 items | 100 | 51.5 | 41.5 | 48.1 |
| Boarding and standing up, every fifth time with all three views | 50 | 50.5 | 48.9 | 52.3 |
| Rounds along the shore with a shoal, a rock, turning and backing out | 8 | 50.7 | 49.9 | 52.2 |
| Saving and loading at the helm | 20 | 49.8 | 45.1 | 46.6 |

* None of them keeps losing memory. After the first rounds the free memory stays level or rises: with saving and loading it was 48.0 after round five and 48.1 after round twenty.

### Boat functions (720p, both mods, a virtual gamepad)

The pictures of each run were looked at. No run had a script error or a failed allocation.

* **All seven boats:** boarded, rowed ahead, turned, backed up in each of the three views, and left (244 steps, 21 pictures). Four of them stand in the world, the other three were placed by the test.
* **At the helm** (77 steps, 16 pictures): in every view the right stick turns the view all the way round in both directions and up and down to its limits. R3 changes the view, holding it centres the view. Looking around never turned the boat. Cruise, inventory and main menu work at the helm. After saving and loading aboard, the seat and the view are the same.
* **Companion, cargo and the rest** (103 steps, 18 pictures): a companion boards, sits, rows along in all views, stands up and gets out once the player stands on firm ground. The cargo chest hides and comes back. The boat menu, the lantern and towing work. A boat left while moving drifts, can be boarded again while it drifts, and is still there after a trip to Balmora and back. Saving and loading ashore works.

### Every display setting (both mods, a virtual gamepad, 34 steps each)

On foot at the dock, aboard in each of the three views, the inventory with a tooltip, a category and two tabs, then a tavern with people. Each run finished without a fault in its log. The renderer compares a sample of the draws it copies for the left eye with freshly made ones.

| Setting | Pictures looked at | Copied draws compared | Different |
| --- | ---: | ---: | ---: |
| 1080p | 13 | 818 | 0 |
| 1080p 3D, over-under | 13 | 593 | 0 |
| 1080p 3D, side by side | 13 | 575 | 0 |
| 720p | 13 | 874 | 0 |
| 720p 3D, over-under | 13 | 697 | 0 |
| 720p 3D, side by side | 12 | 1,025 | 0 |
| 1080p 3D, frame packing (24 pictures a second) | 12 | 878 | 0 |
| 720p 3D, frame packing (30 pictures a second) | 13 | 412 | 0 |

* The 3D pictures are right in both eyes in the over-under and side by side settings. For frame packing the emulator shows only one eye. The other one has to be checked on the console.
* **Set up like the console this package is for:** 1080p frame packing, all switch files of the release, the four SPU files and the view distance of that console. The same 34 steps ran twice, once at full picture size and once with the adaptive size, which went from 1080p to 900p and back. No fault in either log, no SPU job failed, and the 26 pictures are right. 1,636 copied draws of the left eye and 1,759 of the right were compared, none was different.

### The small map (one run each)

* After 23 arrivals (15 halls, 8 places outdoors) floors, ground or the sea were black on the small map at 14 places in 5.35 and at 13 in 5.36. So this fault is older than this package. Its cause is not found yet. (The two log problems of each run are two misspelled halls in the test's own list.)

### Split screen (both mods, two virtual gamepads)

* **720p over-under** (two runs): SplitscreenMP was started from its Mod Config page with player 2 as a copy of player 1. Both players walked and turned outdoors and stood in a tavern with people. Player 2's own menu and player 1's inventory window worked. "Save both and leave" wrote both characters and gave the whole picture and the full view distance back to player 1.
* No fault in either of these logs. 3,790 copied draws were compared, none was different. The least free system memory was 50.0 MiB.
* **720p frame packing** for a SimulView display (one run): the page offers player 1's picture for the left eye and player 2's for the right. Joining, walking, the tavern, player 2's menu and player 1's inventory window worked there too. No fault in the log, 1,776 copied draws compared, none different, least free system memory 51.1 MiB. The emulator shows only the left eye, so nobody has seen player 2's picture in this mode yet.
* The view outdoors ends at 1,024 units while two play. That limit is in 5.35's program as well, and nothing in 5.36 touches it.

The project's original "save" and "physics" gates fail for these runs as they did for 5.35, because the runs load an existing save. The results file lists every run with its settings, its memory figures and any problem in its log.

## Host tests

| What was compared with the original | Amount | Result |
| --- | --- | --- |
| Skipped rays of the hull test against the physics engine, in random worlds with terrain, scaled and rotated shapes | 27 million rays | no wrong answer; 23 of 23 deliberately broken versions noticed |
| The boat's collision script, old against new | 1.2 million rays in 6 random series and 51 fixed situations | every answer equal; 14 of 14 broken versions noticed |
| 5.35's own collision test on the new script | 63 situations, 4 ways | passed |
| Oar movement in the engine against the script | 192,000 frames, 12 kinds of rower and stroke | equal to the last bit |
| Reading animation files | 480,000 random tracks with 38 million keys, and 67,000 damaged files | equal to the last bit; 11 of 11 broken versions noticed |
| Vector names of the script interface | 66,927 lines of values and error texts | equal |
| Shared script code | 206 script files, 1,854 script environments | equal |
| Inventory scripts (list, grid, categories, tooltips, scroll bar) | random packs and random use over all seeds | the same rows, texts and pictures; 43 of 43 broken versions noticed |
| Search for window drawing batches | random windows | equal; 12 of 12 broken versions noticed |
| Sound files and whole-file reads | all sound files of the boat, random files | equal |

Files of the original program that 5.36 replaces for the first time were first rebuilt unchanged. Each one came out identical to the shipped one, byte for byte, before anything was edited.

## Not tested

* Anything on a console: frame rate, free memory over a long session, Move control, HDMI frame packing, split screen.
* Player 2's picture in frame packing, and split screen with one player indoors and the other outdoors.
* The two-hour session with both mods that the memory target asks for.

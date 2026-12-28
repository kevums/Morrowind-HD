# Morrowind HD 5.36 for PS3

This is a hardware test update for **OMWP00010**. Install it over 5.35 (or any earlier version). It includes the ESP. Keep a backup of your saves and the 5.35 PKG. No console settings, button assignments or save formats change.

It contains everything from 5.35. What is new was built and tested on a PC (host tests and the RPCS3 emulator). **Nothing in it has run on a console yet.** The [test results](Tests.md) say which claim rests on what.

## What is new

**Boat**

* The hull test that cost most of the frame at the helm now looks at the shapes near the hull once per move. In open water nearly every one of its rays (274 a step for the gondola) is answered without asking the physics engine. The answers are the same ones, so shores, docks, rocks and other boats stop the boat exactly as before.
* The oar movement is calculated in the engine instead of the script, with the same result.
* Boarding, standing up and changing the view no longer empty the game's caches, and the animations they need stay loaded. In 5.34 each boarding took more than 4 MiB for good.
* The first boarding of a session loads the rowing animations faster.
* The boat's seven sound files load without the slow detour through the general sound decoder.

**Inventory**

* Opening, scrolling, changing the category and closing do far less work: rows, icons, buttons and tooltips are only made again when something about them changed.
* The game no longer builds its own hidden item list behind the mod's window.
* The window's drawing memory is cut to what it uses.
* The "Object is not available" errors are gone. They came from picked-up items whose old place in the world was read again.
* **One thing behaves differently, on purpose:** at a chest the buttons now always start on the chest's side, at a merchant always on your own side. Until now the side was picked at random at every start of the game. Select still switches sides.

**People and creatures close by**

* People close by are drawn a quick way: only their new pose is worked out for each frame. There was room for 64 body parts a frame, which is five to eight people. Everybody beyond that fell back to the slow way and stayed there, often for the rest of the session. Now there is room for 256, and nobody is left on the slow way for good.
* Eight creatures with many parts (dremora, scamp, clannfear, lich, pack guar and the three larger kwama) never used the quick way. Now they do.

**Memory and scripts**

* Scripts of all mods share their code in memory instead of keeping one copy per script.
* A leak in the engine is closed: every change between first and third person kept the old skeleton and its animations.
* Reading a file for a script takes one block of memory instead of growing in steps.
* A census of the scenery that ran in towns in every release, and was only meant for tests, is off.
* The log of late frames missed 98 of 100 frames on the console. It now finds them all, so the next long session shows what the late ones are made of. This changes nothing in the game.

## What to check on the console

Use a spare save, and please go in this order.

1. Install over the current version. Start a save with both mods on.
2. **Boat, DualShock 3:** board the gondola in Sadrith Mora and row in open water for a minute, turn hard, use cruise (L3). The right stick looks around in each of the three views, R3 changes the view, holding R3 centres it again.
3. **Boat at land:** scrape along a dock, run onto a beach, back out, turn in the harbour. It should stay smooth.
4. **Boat, Move** (and Dual Move if you use it): look with the wand in each view, change the view, row with the wands.
5. **Inventory:** open it with a full pack, scroll to the end and back, change tabs and categories, open a container and a merchant, travel and open it again.
6. **A crowded place** such as the Balmora or Vivec streets: walk up to several guards and people and look around.
7. Play for 30 minutes or more with both mods on. Then say that the session is ready to be pulled.

If anything looks or plays differently from 5.35, that is a fault. Please note what you did, and do not start the game again before the logs are pulled.

## Known and unchanged

* In first person at the helm the hands and oars are outside the picture until you look down or to the side. 5.35 does the same.
* The view turns with the boat. A view that stays fixed to the world while the boat turns would be a new option; tell me if you want it.
* The companion window stays the game's own.
* In split screen the outdoor view ends at 1,024 units, in thick fog, as in 5.35. An empty file `split-range-original` in the folder named below gives 2,048 units back.
* The small map sometimes shows floors, ground or the sea in black after you arrive somewhere. 5.35 does it just as often (in the emulator at 14 of 23 places, 5.36 at 13). Only the map picture is affected. I have not fixed it.

## Starting split screen

1. Connect two gamepads (ports 1 and 2). In Options, Video choose **720P 3D OU / 30** for one player above the other, with the TV in 2D, or **720P 3D FP / 30** for a SimulView display. Restart the game.
2. Press START, open **Mod Config** and go to **SplitscreenMP**.
3. Choose with left and right: "New from Player 1" copies your character, "Create a character" makes a new one. Press "Start SplitscreenMP" and close the menu.
4. "Save both and leave" on the same page ends it.

In any other video setting, 1080p frame packing included, the button only says "Requires a 720p two-view mode".

## Switch files

Each of these brings one part of 5.35 back. Create an empty file with the name in `/dev_hdd0/game/OMWP00010/USRDIR/config/`, then restart the game. Delete the file to go back. They are for finding a fault, not for normal play.

| File | What it does |
| --- | --- |
| `hull-scope-off` | The boat asks the physics engine for every ray again |
| `hull-verify` | Checks every skipped ray against the physics engine and logs any difference (slow) |
| `oar-native-off` | The oar movement runs in the script again |
| `helm-look-original` | Looking around with the Move controller as before 5.35 |
| `view-cache-cleared` | Changing the view empties the game's caches again |
| `old-bones-kept` | The engine leak at view changes is back |
| `anim-files-dropped` | Animations of the last views are not kept |
| `lua-share-off` | Every script keeps its own copy of its code |
| `lua-ui-original` | The mods' windows are laid out by the original code |
| `lua-ui-verify` | Lays them out both ways and logs any difference (slow) |
| `ui-buffers-original` | The original size of the windows' drawing memory |
| `hud-hints-off` | The plain search for drawing batches (also a switch of earlier versions) |
| `hidden-lists-built` | The game builds its hidden item lists again |
| `registry-spent-wins` | The old handling of picked-up items |
| `bridge535-original` | The window drawing from before 5.35 (a switch of 5.35) |
| `pose-queue-64` | The old limits for drawing people and creatures the quick way |
| `ordinary-census-on` | Turns the scenery census on. The old name `ordinary-census` does nothing any more |

{CONTROLS}

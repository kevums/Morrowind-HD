# Morrowind HD 5.37 for PS3

This is a hardware test update for **OMWP00010**. Install it over 5.36 (or any earlier version). It includes the ESP. Keep a backup of your saves and the 5.36 PKG. No console settings or save formats change. **The buttons in the inventory windows change**, as you asked. A setting brings the old ones back.

It contains everything from 5.36. What is new was built and tested on a PC (host tests and the RPCS3 emulator). **Nothing in it has run on a console yet.** The [test results](Tests.md) say which claim rests on what.

## What is new

**Sharing with a companion works in the new windows**

Until now your side was the new window and the companion's side was the game's old one. An item carried from one to the other never arrived. The 5.36 README should have warned you about that and did not. Now both sides are new windows. You can take, give, carry items across with the pointer, and use or equip an item on either side. The companion puts on better clothes and weapons as before, and the warning about the profit at the end is still there.

**One set of buttons for all inventory windows**

The bar at the bottom of the screen shows what each button does in the window you are in. Move + Navigation: Cross, Square, Triangle, Circle and Select are the ones on the wand.

The game now sends the wand's Square, Triangle and Select to these windows itself. Before, they only arrived if the console listed the wand as a second gamepad. In the emulator they never arrived.

| | Own pack | Chest or corpse | Merchant | Companion |
| --- | --- | --- | --- | --- |
| **Cross** | Use or equip | Take, or put in from your side | Buy, or sell from your side | Take, or give from your side |
| **Square** | **Drop** | **Take all** | Make the offer | Pick up to carry |
| **Triangle** | Mark as favourite | Dispose of a corpse; favourite on your side | Favourite on your side | Stats of the companion; favourite on your side |
| **T or Move button** (wand) | Pick up to carry | Pick up to carry | Buy or sell | Pick up to carry |
| **R3** (DualShock 3) | Pick up to carry | Use or equip | | Use or equip |
| **Circle** | Close | Close | Close | Close |

* **How to drop an item:** open your pack, select or point at the item and press Square. If there are several, choose how many. The item lands at your feet. Favourites are protected: they cannot be dropped, sold or given away until you take the mark off with Triangle.
* You can also pick an item up, point past the edge of the window at the world and press T or Cross, as before.
* **While you carry an item:** Cross or T puts it down where you point, Square puts it into the window you are in, Circle puts it back where it came from. With the wand, pull T once to pick up and once more to put down. Do not hold it. On a DualShock 3 the item stays beside its row after R3 until you push the left stick; then the pointer carries it.
* **When the game asks how many:** it starts with all of them. D-pad left and right change the number, L1 and R1 go to one and to all. Square is OK on the wand (Cross clicks where you point); on a DualShock 3 it is Cross or Square. Circle or Triangle cancels.
* The D-pad selects an item in every window. The description now stands beside the selected item. The selection stays until you move the pointer on purpose.
* **L1 and R1** change the category (weapons, armor, potions and so on). The Navigation controller has only L1: it goes to the next one and starts again after the last.
* **Select** or the pointer changes between your side and the other side. On a DualShock 3 a short press of L2 or R2 does it too. In your own pack L2 and R2 change the tab, and Select sorts by the next column.
* **DualShock 3 only:** hold L2 with Cross to move one of a stack, R2 with Cross to move the whole stack without being asked. Hold either one with Square on your side of a chest to put everything in.
* At a chest, a merchant and a companion the buttons start on the other side, as in the game's own menus. 5.36 started on your own side at a merchant.
* **To change the price at a merchant:** with the wand, point at -, + or Max in the merchant's window and pull T. On a DualShock 3 hold L2 (1 gold) or R2 (5 gold) and press left or right on the D-pad.
* In the game's own boxes, such as a mercenary's warning, point at the button and pull T.
* **To change a button:** Mod Config (or Options, Scripts), Inventory Extender Redone settings, then down to Keybinds. The bar follows your choice. Buttons you had already changed there stay as they are. **PS3 button layout** on the same page brings the 5.36 buttons back when you switch it off.

**The DualShock 3's pointer works on every screen**

The left stick already moved a pointer in the title and pause menu, the inventory, the map, magic, stats and the journal. Message boxes, resting, travel, training, buying spells, repair, level up and a few more had none. Now the left stick brings the pointer up there as well, and Cross clicks where it stands.

* The pointer stays after a click for as long as you are in that window. Before, it vanished every time, and the next Cross meant the highlighted entry instead. When a click opens or closes a window, push the stick again.
* The D-pad puts the pointer away and selects entries as before. Until you push the stick nothing is different.
* **With Move + Navigation** the wand has the pointer. If a DualShock 3 is switched on as well, its left stick can take it over. The wand gets it back as soon as you move it or press one of its buttons.

**Vivec's cantons are there when you arrive**

The game decided what to load by the distance to the middle of a building. A canton is so large that its wall can be close while its middle is still out of range, so it waited behind hundreds of small things. On your console a canton 1,500 units away came 11 seconds after the loading screen had closed. Now the distance to the outside of a large building counts, and those close by are loaded before the loading screen closes. This helps every large building, not only Vivec's.

**The small map**

The 5.36 README said that the small map sometimes shows floors, ground or the sea in black after you arrive somewhere, and that I had not fixed it. In the emulator that was so at 13 of 23 places. Now it is right at all 23. There were three faults:

* If one object on the map needed a surface effect that this version draws with a substitute, the whole picture was thrown away. Your console logs show that for a third to a half of the pictures.
* In some pictures parts were missing. The game now takes up to three pictures and keeps the most complete one.
* A finished picture could get lost on its way to the screen, and the map stayed black.

I have only ever seen the last two in the emulator. How the map looks on your console is worth a look.

**About 4 MB more free memory**

In the emulator 59 MB are free in Balmora with both mods on. With 5.36 it was 55 MB. With the mods off it is 66 instead of 61 MB. Four of the program's own tables take less room now: the list of the game's files, the functions of the scripts, the drawing lists of the windows and the program's table of functions. Nothing was left out, and nothing looks or plays differently. The room is for scenery: the game stops loading more of it when less than about 9 MB are left.

## What to check on the console

Use a spare save, and please go in this order.

1. Install over the current version. Start a save with both mods on.
2. **Own pack:** drop an item with Square, pick it up again, drop some of a stack. Mark something as favourite and try to drop it. Look whether the bar at the bottom says what the buttons do.
3. **A companion:** take something, give something, carry something across with T. Close the window and look whether the companion wears what you gave.
4. **Chest, corpse, merchant:** take all with Square, take one thing with Cross, sell something, make an offer with Square.
5. **The pointer (DualShock 3):** title menu, pause menu, Options, inventory, a message box, resting. Push the left stick, click with Cross, then use the D-pad again.
6. **Vivec:** arrive by silt strider, then go in and out of a canton and walk across the bridges. Are the cantons there when the picture comes up? Does the loading screen take noticeably longer?
7. **The small map** after each arrival: is anything black that should not be?
8. Then play for 30 minutes or more with both mods on, the boat included, and say that the session is ready to be pulled.

If anything else looks or plays differently from 5.36, that is a fault. Please note what you did, and do not start the game again before the logs are pulled.

## Known and unchanged

* In first person at the helm the hands and oars are outside the picture until you look down or to the side. 5.36 does the same.
* The view turns with the boat. A view that stays fixed to the world while the boat turns would be a new option; tell me if you want it.
* "World view" of the game's own inventory does not exist in the new windows.
* Until you push the left stick for the first time, the pointer stands in the upper left corner of the menus. In the title and pause menu the entry under a hidden pointer can stay lit beside the selected one. Both only look odd.
* After a very short flick of the left stick the pointer can lie on an item that is not lit yet. The next small push lights it.
* Now and then one picture of a loading screen, 2 MB, stays in memory after you arrive somewhere. 5.35 and 5.36 do the same. It stays at one picture, however often you travel, and I have not found the cause yet.
* In split screen the outdoor view ends at 1,024 units, in thick fog, as in 5.36. An empty file `split-range-original` in the folder named below gives 2,048 units back.

## Starting split screen

1. Connect two gamepads (ports 1 and 2). In Options, Video choose **720P 3D OU / 30** for one player above the other, with the TV in 2D, or **720P 3D FP / 30** for a SimulView display. Restart the game.
2. Press START, open **Mod Config** and go to **SplitscreenMP**.
3. Choose with left and right: "New from Player 1" copies your character, "Create a character" makes a new one. Press "Start SplitscreenMP" and close the menu.
4. "Save both and leave" on the same page ends it.

In any other video setting, 1080p frame packing included, the button only says "Requires a 720p two-view mode".

## Switch files

Each of these brings one part of an earlier version back. Create an empty file with the name in `/dev_hdd0/game/OMWP00010/USRDIR/config/`, then restart the game. Delete the file to go back. They are for finding a fault, not for normal play.

New in 5.37:

| File | What it does |
| --- | --- |
| `companion-window-original` | The companion's window is the game's old one again, on both sides |
| `wand-buttons-original` | The game does not send the wand's Square, Triangle and Select to the new windows, as before |
| `pad-pointer-original` | The DualShock 3's pointer as in 5.36: not in every window, and gone after each click |
| `large-scenery-original` | Large buildings are loaded by the distance to their middle again |
| `local-map-original` | The small map takes its pictures as in 5.36 |
| `file-map-original` | The list of the game's files takes as much room as before |
| `lua-functions-apart` | Every script type has its own copies of its functions again |

From 5.36:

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

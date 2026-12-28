# 5.40 test evidence

**5.40 has not run on a console yet.** Two things differ from 5.39: one part of the program, which takes places out of memory, and ten files of the boat mod, three of them new. All other files of the game are the same, except the lists that name these files, the table that belongs to the program, and the version number. For everything else the reports of 5.37, 5.38 and 5.39 still hold (`outputs/OpenMW-5.37/Tests.md`, `outputs/OpenMW-5.38/Tests.md`, `outputs/OpenMW-5.39/Tests.md`). They are not repeated here.

The kinds of evidence are kept apart:

* **Physical PS3:** logs of your console, from versions before this one.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC, played by scripts. Its frame times and memory figures only compare with other emulator runs.
* **Checks on the PC:** the boat mod's own scripts in a small stand-in world, and files compared with each other.

[Test-results.json](Test-results.json) lists every run with its settings, its memory figures and any problem in its log.

# The boats

## The fault with the storage chests in 5.31 to 5.39

The two-hour test of 5.38 kept 26 saves. In all of them the skiff at Ebonheart had ten storage chests instead of five, two in each place, and the canoe at Gnaar Mok had two instead of one. The mod itself knew only the newer set. A save of a 5.39 run showed the step before that: after a load far away, the mod no longer knew the boats at Dagon Fel and Ebonheart at all.

## RPCS3: boats and chests in 5.40

Two runs with the finished boat scripts. Every chest got a different amount of gold, so that the log shows which chest is which.

**`chests540`: a new game's boats** (98 steps, no error in the log)

| What happened | Gondola, Sadrith Mora (1 chest) | Skiff, Ebonheart (5 chests) |
| --- | --- | --- |
| Gold put in | 1 chest, 1 lantern | 5 chests, 2 lanterns |
| Player far away until the place was out of memory, then back | the same chest, gold still in it | the same five, gold still in them |
| Two loads of a save made far away, then back | the same | the same |

After that the gondola was rowed away from its dock and **Reset boat positions** was used four times:

| Where the player was | Result |
| --- | --- |
| On the gondola | It stayed where it was, and the answer says so |
| Beside it | Exactly at its home place, with chest, gold and lantern |
| In Balmora, with the boat's place out of memory | The same |
| In Balmora, right after a load | The same |

The gondola could be rowed normally afterwards.

**`oldchests540`: a save with doubled chests** (38 steps, no error in the log)

This save comes from the two-hour test of 5.38. It has ten chests at Ebonheart and two at Gnaar Mok.

| Place | Before | After the first visit | After a save, a load and a second visit |
| --- | --- | --- | --- |
| Ebonheart | 10 chests, 1,023 gold | 5 chests, 1,023 gold, 2 lanterns | the same |
| Gnaar Mok | 2 chests, 3 gold, 2 lanterns | 1 chest, 3 gold, 1 lantern | the same |

The two chests of each pair had different contents, and the remaining chest held both.

## RPCS3: the page in Mod Config

Both runs were played through a simulated DualShock 3, one button press at a time.

| Run | Page's script | Title screen | In the game, gondola rowed away |
| --- | --- | --- | --- |
| `boatpage540` | before its last correction | The page is there. The button answers "Load a saved game first." | The button brought the gondola home. **After Mod Config had been closed on this page, the page was empty the next time**, until it was selected again |
| `boatpage540b` | as delivered | The page is there again after closing and reopening Mod Config | The page is there right away. The button brought the gondola home |

The answer in the game was "Back at the home dock: Dunmer gondola. Was there already: Canoe, Dunmer rowboat, Imperial skiff."

The page now redraws itself each time it is shown, and the old answer is gone then. The page has not been tried with the Move wand yet. That run follows after delivery.

## Checks on the PC: the boat scripts in a stand-in world

The mod's real script ran in a small program that imitates what the game does around it: places that are put away and brought back, objects that cannot be reached meanwhile, saves. All 101 checks passed. 5.39's script shows the fault there, with ten chests and four lanterns. 5.40's keeps five and two over three loads and a walk. It also puts the two sets of an old save together without losing an item, brings a boat home from near, from far, after a load and with the menu open, and leaves it alone while the player stands on it. Another 20 checks cover the page in Mod Config, in English and Russian. All of them passed.

# The crash

## Physical PS3

The fault leaves a line in the log before it can crash the game: "Execution of script … failed". None of the logs I copied from your console between 20 and 22 December has such a line. They go up to 5.35. That does not prove that it never happened, because the line does not have to appear every time.

## RPCS3: the fault in 5.39

Two runs of 5.39 let two nights pass by the game's own clock in Balmora, Ald-ruhn and Gnaar Mok.

| Run | Settings | Error lines | How it ended |
| --- | --- | ---: | --- |
| `folk-on` | 5.39 as delivered | 2 | ran on for ten more minutes, to its end |
| `folk-off` | with the switch file `park-schedule-off` | 5 | **crashed** about two minutes after the first error |

All of these errors came from the script of a boat's lantern. The emulator's log shows where the program was when it crashed: it was about to run the next script in its list. Of the 276 runs I had logs of, only these two had the error. The switch file has nothing to do with it. It was luck which of the two crashed.

## RPCS3: the same program with the correction on and off

`lantern540` lets night fall while the player is in an inn close to the moored gondola. The game then puts the lantern into a place that the player has left. After that the player travels far away and comes back, twice. (30 steps, with the boat scripts of 5.39 on the new program.)

* The lantern's script was stopped once, when Sadrith Mora left memory. No error line, no crash.
* On the way back the lantern burned, at the same place on the boat, and it stayed there while the boat was rowed.
* A tool of mine that reads the game's list of running scripts found no script for a place that was out of memory.

The same run with the switch file `park-scripts-kept` had not been done when this was written.

## RPCS3: two nights and a morning

| Run | What happens in it | Error lines | Scripts stopped | How it ended |
| --- | --- | ---: | ---: | --- |
| `folk540` | the plan on which 5.39 crashed: two nights in three towns, save and load at night | 0 | 2 | to its end (50 steps) |
| `dawn540` | a save made at night, started again shortly before 6:00 by the PS3's clock | 0 | 0 | to its end (19 steps) |

Both used the boat scripts of 5.39 on the new program. Both stopped scripts of `folk540` belonged to boat lanterns. The people of Balmora, Ald-ruhn and Gnaar Mok were at the same places as in 5.39, except for a few who were just coming or going. In the morning all of them were back: 17 people in Balmora and 26 in Ald-ruhn (5.39: 16 and 26).

# Everything else

## RPCS3: the rest of the game on the new program

The runs above used the whole game with all mods. The tests of boarding, six loads in a row, the inventory with Move and Navigation, Vivec, 1080p frame packing and the one-hour test follow after delivery. You get their results in the chat, not in this file.

## Checks on the PC

* The changed part of the program was first built without the change. The result was identical to the part in 5.39, byte for byte. So the difference is the correction and nothing else.
* The finished package was unpacked and compared with 5.39 file by file: 1,220 files, 15 different or new. These are the program, the table that belongs to it, the version number and the files of the boat mod.

## Not tested

* Anything on a console.
* The page in Mod Config with the Move wand. That run follows after delivery.
* Both switch files. `boat-storage-original` was only checked in the stand-in world, `park-scripts-kept` was not checked at all. Both runs follow after delivery.
* Whether the scripts of townspeople can go on running in the same way as those of the lanterns.
* Two boats with companions aboard during a reset in the real game. This was only checked in the stand-in world.
* Upgrading a save that was made on a console.

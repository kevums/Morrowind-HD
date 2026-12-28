# 5.40 test evidence

**5.40 has not run on a console yet.** Two things differ from 5.39: one part of the program, which takes places out of memory, and eleven files of the boat mod, three of them new. All other files of the game are the same, except the lists that name these files, the table that belongs to the program, and the version number. For everything else the reports of 5.37, 5.38 and 5.39 still hold (`outputs/OpenMW-5.37/Tests.md`, `outputs/OpenMW-5.38/Tests.md`, `outputs/OpenMW-5.39/Tests.md`). They are not repeated here.

The kinds of evidence are kept apart:

* **Physical PS3:** logs of your console, from versions before this one.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC, played by scripts. Its frame times and memory figures only compare with other emulator runs.
* **Checks on the PC:** the boat mod's own scripts in a small stand-in world, and files compared with each other.

[Test-results.json](Test-results.json) lists every run with its settings, its memory figures and any problem in its log.

# The boats

## The fault with the storage chests in 5.31 to 5.39

The two-hour test of 5.38 kept 26 saves. In all of them the skiff at Ebonheart had ten storage chests instead of five, two in each place, and the canoe at Gnaar Mok had two instead of one. The mod itself knew only the newer set. A save of a 5.39 run showed the step before that: after a load far away, the mod no longer knew the boats at Dagon Fel and Ebonheart at all.

## RPCS3: boats and chests in 5.40

{BOATS}

## RPCS3: the page in Mod Config

{PAGE}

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

{FAULT}

## RPCS3: two nights and a morning

{NIGHTS}

# Everything else

## RPCS3: the rest of the game on the new program

{REST}

## Checks on the PC

* The changed part of the program was first built without the change. The result was identical to the part in 5.39, byte for byte. So the difference is the correction and nothing else.
* The finished package was unpacked and compared with 5.39 file by file: 1,220 files, {CHANGED} different or new. These are the program, the table that belongs to it, the version number and the files of the boat mod.

## Not tested

* Anything on a console.
{NOT}

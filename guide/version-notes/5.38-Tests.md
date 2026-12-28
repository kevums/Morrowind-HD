# 5.38 test evidence

**5.38 has not run on a console yet.** Its program is the same file as in 5.37, byte for byte. So are all other files of the game except two scripts of the inventory, the list the mod keeps of its own files, and the version number. For everything outside the inventory windows the 5.37 report still holds (`outputs/OpenMW-5.37/Tests.md`). It is not repeated here.

The kinds of evidence are kept apart:

* **Physical PS3:** your report, nothing else.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC, played by scripts with virtual controllers. It shows what the game does. Its frame times only compare with other emulator runs.
* **Checks on the PC:** files compared with each other.

[Test-results.json](Test-results.json) lists every run with its settings, its memory figures and any problem in its log.

## Physical PS3

On 22 December you reported that you cannot drop items. I do not know which version you were playing, and I have not looked at a log of it.

## RPCS3: the fault in 5.36 and 5.37

| Files | Controller | What was tried | What happened |
| --- | --- | --- | --- |
| 5.37 | Move and Navigation | Own pack: pick an item up, point outside the window, T, then the same with Cross | The item stays in the hand, nothing lies on the ground |
| 5.37 | DualShock 3 | The same with R3 and Cross | The same |
| 5.36 | DualShock 3 | The same with Square and Cross | The same |
| 5.37 | Move and Navigation | Own pack: an item chosen with the D-pad while the wand points outside the window, then Cross and T | Nothing |
| 5.37 | Move and Navigation | The same at a chest, with Cross | The item is picked up. It should be taken |

**The cause:** when the inventory opens, the mod asks which of its windows allow dropping. Your own pack opens one frame later than the windows of a chest or a companion. So at that moment no window was open, and the area outside stayed switched off.

## RPCS3: the exact files of 5.38

| Test | Controller | Steps | Result |
| --- | --- | ---: | --- |
| Own pack and chest, the same script as in the 5.37 report | Move and Navigation | 106 | Every one of the written-down states is the same as with 5.37 |
| Own pack, the same script as in the 5.37 report | DualShock 3 | 85 | Drop one, a favourite is refused, categories, put on and take off, drink, eat, pick up and put back, sort, pointer on and off, tabs, close: all right |
| Open ground in front of the player | Move and Navigation | 41 | T puts a cuirass down where the wand points, and its description comes up there. T takes it up again, T in the window puts it back into the pack. Cross puts a spear down |
| Pointer outside the window, then put away with the D-pad | DualShock 3 | 44 | The selected item counts, not the place where the hidden pointer lies: R3 picks up, Cross puts back, Cross uses, Square drops. The map page and back. With an empty hand Cross outside does nothing |
| Open ground in front of the player | DualShock 3 | 61 | Cross puts trousers down where the pointer is, and their description comes up there. Cross takes them up again, Circle puts them back into the pack. A sword the same way. Cross on the empty ground beside it does nothing. A favourite stays in the hand and a message says why; Circle puts it back |
| "PS3 button layout" on, off, on | DualShock 3 | 55 | On: Cross outside drops. Off: the item stays in the hand, as in 5.36. On again: it drops |

None of these runs had a fault in its log, and the pictures were looked at.

In the emulator the wand cannot turn, so its pointer stays in the middle of the screen and the test moves the window away from under it. **How it feels to point with a real wand can only be judged on the console.**

## RPCS3: on the way there

* **An item chosen with the D-pad while the wand points outside** (63 steps, with extra log lines): in your own pack Cross uses it, T picks it up, Circle puts it back and Square drops it. At a chest Cross takes it and T picks it up.
* **A first form of the correction** dropped items, but in that case Cross picked the item up instead of using it. It also made each frame 3.5 ms longer while the wand pointed outside the window, because the game looked for objects behind the pointer in every frame. The delivered form looks eight times a second:

| Average time per frame in the open pack, 6 s each | Pointer in the window | Pointer outside |
| --- | ---: | ---: |
| 5.37 | 21.1 ms | 21.0 ms |
| First form | 21.0 ms | 24.5 ms |
| 5.38 | 22.7 ms | 21.5 ms |

  The runs differ by up to 4 ms from each other, so only the two numbers in one line can be compared.
* Four runs were meant to show taking things off the ground, but the player looked at the sky or at the water. They only show once more that 5.38 drops the item at the feet there and that 5.37 drops nothing.

## Checks on the PC

* The finished package was unpacked and compared with 5.37 file by file: 1,217 files, 4 different. These are the version number, the two scripts and the mod's list of its files.
* The tests of the exact files ran with the same 104 inventory scripts as in the package, byte for byte. They only had the test's own scripts beside them.

## Not tested

* Anything on a console.
* Taking something that belongs to someone off the ground while your pack is open. In the script it counts as theft, as it does with a chest open. I read that, I did not play it.
* A DualShock 3 switched on beside the wand. The emulator has no third gamepad for it.
* Two hours of play in one go. That run starts as soon as you have this package, with its files, and I will report what it shows.

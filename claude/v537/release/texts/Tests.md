# 5.37 test evidence

**5.37 has not run on a console yet.** There are three kinds of evidence, and they are kept apart here:

* **Physical PS3:** only earlier versions. These are the observations the work started from.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC. It proves what the game does, how much memory it uses and that nothing breaks. Its frame times only compare with other emulator runs.
* **Host tests:** parts of the program and the mods' scripts, run on a PC outside the game against the original version.

The 5.36 package has its own test report. It is not repeated here.

## Physical PS3 running 5.34 and earlier

* **Companion and Square:** you reported that an item carried to a companion disappears and that Square no longer takes everything from a chest.
* **Vivec (5.19):** one canton whose wall was 1,513 units from the player came 11.2 seconds after the loading screen had closed, with 25.4 MiB of system memory free. So it was not short of memory. It was waiting for its turn.
* **The small map:** in the sessions where one kind of object was refused by the renderer (code 22), a third to a half of the map pictures were thrown away: 38 of 78, 16 of 33, 14 of 56, 31 of 60 and 18 of 28.
* **The wand:** in 66 pulled sessions since 2 December the game found at most one gamepad when it started, although most of them were played with the wand and the Navigation controller. That list is only written at the start, so it does not prove that the console never lists the wand as a gamepad.

## RPCS3 running 5.37

The program in the package is `full537q`. The parts were finished one after the other during the day, so some runs were made with an earlier program. Each of those lacks only what is named here:

| Program | What it does not have yet |
| --- | --- |
| `full537m`, `full537o` | The last corrections of the DualShock 3's pointer |
| `full537j`, `full537k` | The pointer on every screen |
| `full537i` | Also the last correction of the small map |
| `full537f` | Also the wand's Square, Triangle and Select |
| `large537a` | Also the memory savings; an early version of the small map's change |
| `share537b` | Also Vivec's loading order |

`mapslow537a` is `large537a` with a test part that keeps eight pictures of every map. `tide535a` is 5.35 and `count536a` is 5.36.


[Test-results.json](Test-results.json) names the build of every run.

### The inventory windows with a DualShock 3 (720p, a virtual gamepad)

Each script presses the buttons like a player. After every step the test wrote down both windows, the player's and the other side's belongings and what lies on the ground, and the pictures were looked at. None of the eight runs had a fault in its log.

| Script | Steps | What was played |
| --- | ---: | --- |
| Own pack | 85 | Drop one item and some of a stack, a favourite is refused, use, equip, drink, eat, categories, pick up and put back, sort, pointer on and off, tabs, close |
| Chest, corpse, plant | 87 | Take one, one of a stack, a whole stack, all; change sides, put in, equip from the chest; take from a corpse and dispose of it; a plant offers no "Put in" |
| Merchant, companion, pocket | 99 | Buy, make the offer; take from a companion with a count; Square does nothing in a pocket |
| Sharing | 99 | Sell, raise the offer, a refused offer leaves the window open; a companion gets and gives items both ways, by button and by carrying; Circle puts a carried item back; the companion equips; Stats |
| The rest | 110 | A mercenary who loses by the trade warns, and "return" takes nothing; whole stacks; the icon grid; a favourite cannot be sold; a price that is too high is refused; picking a pocket |
| Picking up with R3 | 43 | In your own pack the item hangs beside its row until the stick brings the pointer; Circle puts it back, and the next Cross uses the selected row |
| Your settings from 5.36 | 79 | At the first start Square and R3 change places once. With "PS3 button layout" switched off, by command and on the options page itself, Square picks up as in 5.36; switched on again it drops. Buttons you have set yourself stay |
| The mercenary quits | 27 | His warning comes up with the game's own hint at the bottom, "Let the mercenary quit" closes the window |

### The inventory windows with Move and Navigation (720p)

The emulator plays the wand and the Navigation controller from two virtual gamepads. Its wand cannot turn, so the pointer stays in the middle of the screen and the test moves the window under it. **How it feels to point with a real wand can only be judged on the console.**

| Script | Steps | What was played |
| --- | ---: | --- |
| Own pack and chest | 106 | Square drops one and some of a stack, T and the Move button pick up, T puts down, Circle puts back, Cross equips, takes and puts in, the Navigation's Cross uses the item chosen with the D-pad, Triangle marks a favourite, L1 changes the category, Select changes the side, Square takes everything |
| How many | 67 | Take five of seven, carry three of four, cancel, L1 for one, drop single scrolls |
| Companion | 84 | T carries items both ways, Cross gives and takes, Square picks up and puts down, Triangle opens Stats, Circle closes, the mercenary's warning comes up |
| The first script again, with the wand also listed as a gamepad | 106 | One press still does one thing |
| Merchant | 44 | Cross buys, T sells, T on "Max" raises the price, a refused offer leaves the window open |
| Offers | 69 | The merchant takes an offer: the window closes, goods and gold change hands. At "Max" he refuses: "Your offer is refused." appears and the window stays. While the mercenary's warning is open, Circle, Square and Triangle do nothing |
| The companion window's Close button | 24 | T closes it. Pulled six times very fast at a mercenary who loses by the trade, his warning opens once |

* In the game's own boxes, the mercenary's warning for example, you point at the button and pull T. The D-pad moves the highlight there, but Cross on the Navigation controller presses what the pointer is on. That is how the game has always done it.
* T is one short pull to pick an item up and another to put it down. Holding it down while you move, like a mouse, carries nothing.

### The DualShock 3's pointer (720p, a virtual gamepad)

You asked that the pointer works with the DualShock 3 on every screen. Here a helper on the PC found the pointer in the emulator's picture, moved the left stick until it stood on a button, and pressed Cross. So every "clicked" below is a real click at the place the pointer shows.

| Screen | Clicked with the pointer | What happened |
| --- | --- | --- |
| Title menu | Continue, Options, Load, Mod Config | each one opened |
| Options | one switch twice without moving, a tab, OK; on the page of the inventory mod the scroll bar and "PS3 button layout" | On and back to Off, the tab opened, closed; scrolled, switched off |
| Load, Mod Config | an entry, then Cancel and Back | chosen, closed |
| "The currently selected master files and plugins do not match …", while a save loads | Yes | the save went on loading. Before the last change the stick did nothing here |
| Pause menu | Save, Options, Exit | each one opened |
| "Return to the main menu?" | No | back in the pause menu. After that the D-pad and Cross opened the lit entry; in 5.36 Cross still pressed what the hidden pointer was on |
| Journal, scroll, book | Close; Close; Next and Close | closed; closed; next page, closed |
| Resting and waiting | the bar for the hours twice, Cancel | 1 hour became 12, then 17; closed |
| Quick keys | a slot, OK | the box for the slot opened, closed |
| Level up | three attributes, Done | raised, closed |
| Travel, training, enchanting, spell making | the button that closes | closed |
| Buying spells, repair by a merchant | a spell, the damaged sword, OK | bought and repaired: 99 gold before, 88 after |
| Talking | a topic, Persuasion, its Cancel, Goodbye | answered, opened, closed, closed |
| Alchemy, repair with your own tool | an ingredient, Cancel; the tool box and its Cancel | put in, closed; opened and closed |
| Recharging | Cancel | closed |
| Making a character | Back in the class box; a race, Back; a class, Back; a birth sign, Back | the page before each time; race, class and birth sign chosen |
| New inventory: own pack | an item with Cross, Square on it, a category, the Magic tab | taken off, dropped, shown, opened |
| New inventory: chest | Cross on an item in the chest and on one of yours, R3 | taken, put in, used |
| New inventory: companion | Cross on an item; "Return to Companion Share display" in the mercenary's warning | taken; the window stays, and the next Cross takes the selected item |
| New inventory: merchant | Glass Cuirass, Offer, Cancel | put on the list; "I cannot afford this transaction."; closed |
| The game's own inventory (inventory mod off) | an item with Cross, a category, the Magic tab | equipped, shown, opened |
| The game's own chest and merchant windows | an item in the chest, one of yours, Close; an item at the merchant, Cancel | taken; picked up on the pointer; closed; put on the list for 38 gold; closed |

* The pointer was also seen on the map, magic, stats and review pages. No click was tried there.
* 5.36 had no pointer for the DualShock 3 in these places: message boxes, resting, level up, travel, training, buying spells, repair, talking someone round, and the question while a save loads.
* **Found and corrected on the way:** the question while a save loads took no stick at all. After a box over the new inventory windows the first Cross pressed at a place nobody could see. So did the first Cross after R3 had picked an item up in your own pack and Circle had put it back.

### Vivec (720p, view distance 5,165, the same as on the console this package is for)

The same earlier program (`large537a`) with and without `large-scenery-original`. Ten arrivals and a flight past the cantons.

| | 5.37 | With `large-scenery-original` (5.36's order) |
| --- | --- | --- |
| Foreign Quarter after the silt strider | there 0.5 s before the picture | not there 20 s later |
| The other arrivals | in time | in time |
| Loading outdoors, s | 3.4, 1.9, 1.5, 1.3, 1.9, 2.4, 2.3, 2.4 | 3.5, 1.9, 1.2, 1.3, 1.7, 2.1, 1.9, 1.9 |
| Walls missing during the flight | none | none |
| Least free system memory, MiB | 52.4 | 52.8 |

* So outdoor loading takes about 0.2 s longer in the emulator. The player stands at the same height after every arrival in both.
* **The same route on the program in the package** (`full-vivec`): the Foreign Quarter was there 0.4 s before the picture, the large buildings of the other arrivals 0.5 to 2.1 s before it. Loading outdoors took 3.0, 1.5, 1.2, 1.1, 1.7, 2.0, 1.8 and 2.2 s. The least free system memory was 57.9 MiB, 5.5 more than before the memory savings.

### The small map (720p, 23 arrivals: 15 halls, 8 places outdoors)

| | 5.35 | 5.36 | 5.37 |
| --- | ---: | ---: | ---: |
| Places where floors, ground or the sea were black on the map | 14 | 13 | 0 |
| Times the finished picture was thrown away and taken again some seconds later | 24 of 49 | 20 of 46 | 2 of 33 |

* One run each. Both times in 5.37 were in the Guild of Mages in Vivec, where the map then came with the third try.
* Before the last correction five halls were still black in 5.37 (`full-maps3`): Vivec's and Sadrith Mora's guilds of mages, the South Wall Cornerclub, the Hlaalu Council Manor and the Temple in Balmora. The finished picture had been put where the emulator still remembered an older one. All five are right now.

### Memory (720p unless a line says otherwise)

Free system memory while standing in Balmora after loading a save, nothing touched, in MiB:

| | Mods off | Both mods on |
| --- | ---: | ---: |
| 5.37 | 65.9 | 59.1 |
| 5.36 | 61.4 | 55.3 and 54.7 |

The four savings: the list of the game's files, the functions of the scripts, the drawing lists of the windows, and the program's table of functions. The last one is 1.25 MB smaller. A check compared the finished program with a twin that has the full table: all 136,620 stored addresses and 783,503 calls lead to the same functions.

**Repeating things, both mods on.** Free system memory at the same place, in MiB:

| What was done | 5.37: before, least, at the end | 5.36: before, least, at the end |
| --- | --- | --- |
| Boarding and standing up five times, all views | 55.5, 53.9, 57.1 | 51.3, 50.1, 53.0 |
| Saving and loading at the helm, six times (5.36: twenty) | 51.6, 46.4, 48.1 | 49.8, 45.1, 46.6 |
| Boat, windows and a tavern, set up like the console (1080p frame packing) | 53.7, 51.5, 55.9 | 49.2, 47.3, 52.3 and 50.1, 47.7, 51.5 |

* Nothing keeps losing memory: with saving and loading it was 50.1 after round one and 49.9 after round six.
* Saving and loading gained only 1.9 MiB. In that run one picture of a loading screen, 2 MB, stayed in memory from the first arrival on. This happens now and then in 5.35 and 5.36 as well. It stayed at one picture through all rounds. I have not found out what keeps it.

### Every display setting

The program and the mods of the package, both mods on, a virtual gamepad: on foot at the dock, aboard in two views, your own pack with the D-pad's selection and with the pointer, then a tavern with people. The renderer compares a sample of the draws it copies for the left eye with freshly made ones.

| Setting | Steps | Pictures looked at | Copied draws compared | Different | Least free system memory, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1080p | 25 | 7 | 78 | 0 | 47.5 |
| 1080p 3D, over-under | 25 | 7 | 58 | 0 | 49.3 |
| 1080p 3D, side by side | 25 | 7 | 54 | 0 | 49.2 |
| 720p 3D, side by side | 25 | 7 | 528 | 0 | 51.1 |
| 720p 3D, over-under (the split-screen run) | 28 | 14 | 2,722 | 0 | 54.3 |
| 720p 3D, frame packing (30 pictures a second) | 25 | 7 | 91 | 0 | 48.0 |
| 1080p 3D, frame packing (24 pictures a second), set up like the console | 34 | 13 | 1,037 | 0 | 51.5 |

* No fault in any of these logs. Plain 720p is the setting of all the other runs in this file.
* In the two side by side runs and in 720p frame packing the pointer lay on an item that was not lit. The test pushes the stick for only a quarter of a second there, two or three pictures long in the emulator. One more run in side by side (27 steps) looked into it: the next small push lit the item under the pointer and showed its description, and Square dropped exactly that item.
* The 3D pictures are right in both eyes in the over-under and side by side settings. For frame packing the emulator shows only one eye. The other one has to be checked on the console.

### Split screen (720p over-under, both mods, two virtual gamepads)

* SplitscreenMP was started from its Mod Config page with player 2 as a copy of player 1 (28 steps, 14 pictures). Both players walked, turned, went separate ways and stood in a tavern with people. Player 2's own menu and player 1's new inventory window worked.
* No fault in the log. 2,722 copied draws were compared, none was different. The least free system memory was 54.3 MiB, in 5.36 it was 50.7.
* When the players had gone too far apart, player 2 was brought back to player 1. That is the rule of split screen since 5.35.

### The switch files of 5.37 (720p)

* **All of them together, except the pointer's** (34 steps, Move and Navigation): the wand's Square and Triangle do nothing in your own pack, T still picks up, and a companion opens the game's own windows on both sides, as in 5.36. No fault in the log.
* **`pad-pointer-original`** (16 steps, DualShock 3): the resting window takes no pointer from the stick, and in the quick keys the pointer is gone after a click, as in 5.36.
* `large-scenery-original` was also tried by itself, see Vivec.

### Not a fault of this version

* The project's original "save" and "physics" gates fail for these runs as they did for 5.35 and 5.36, because the runs load an existing save. The results file lists every run with its settings, its memory figures and any problem in its log.
* Error lines that the tests caused themselves: ten each in the earlier small-map runs (two misspelled names of halls), four each in `padtour-1` and `padclicks-3` (the recharging window opened without a soul gem, or with an empty one), six in `mshare-2` (the test closed a window by command while the mercenary's warning lay over it, and the run ended there).
* The error line in `stored-1` was a real fault of my scripts: with the new button layout switched off, Square and R3 stayed exchanged until the next start. It is corrected, and `stored-2` shows it.
* The first programs with the memory savings stopped while starting, because one of them wrote a line to the log before the log existed. That was found before anything was packaged, and those programs are not used.

## Host tests

| What was compared | Amount | Result |
| --- | --- | --- |
| Inventory scripts of 5.37 (list, icon grid, categories, tooltips, scroll bar, sorting) against the original ones | random packs and random use, two seeds each | the same rows, texts and pictures |
| Wand buttons: pressed, held while a window opens, let go, window closes while held | 200,000 random frames against a plain model | equal |
| New program parts against the ones they replace: kinds of memory access that a console cannot do in video memory | every new part | none added |
| The rules of the DualShock 3's pointer: stick pushed and let go, D-pad, clicks, windows that open, close and open again, the wand taking over | 400 random plays of 1,000 events each against a plain model, and the fixed cases | the pointer is up exactly when a new push of the stick has brought it up |
| The list of the game's files: every question the game asks about names and folders, new list against old | 6,274,660 answers in 200 lists | equal; all 13 versions broken on purpose were noticed |
| Functions shared between the mods' scripts | 6.3 million random calls in two script engines; 66,927 lines of what a script can see | right; equal |
| The stored buttons: first start after 5.36, the layout switched off and on, buttons the player sets, restarts | 21,008 checks in 1,000 random sequences, two seeds | the 5.36 pair is exchanged once and comes back with the old layout; the player's own buttons stay |
| The windows' drawing lists | 5.35's own test of that part, plain and with memory checks | passed |

Files of the original program that 5.37 changes were first rebuilt unchanged. Each one came out identical to the shipped one, byte for byte, before anything was edited.

## Not tested

* Anything on a console: the wand's real aim, Vivec's loading, free memory over a long session, frame rate, HDMI frame packing in both eyes.
* Two hours of play in one go, and the longer runs for the boat, for using items and for very full bags on the finished program. They start as soon as you have the package, and I will report what they show.
* A DualShock 3 switched on beside the wand. The emulator has no third gamepad for it, so its rules were only tested outside the game.
* The wand's pointer in a question that comes up while a save is loading. It does not work there, as before: the D-pad and Cross on the Navigation controller answer it.
* Player 2's pointer in split screen. It was not changed.
* Typing a name and making a class of your own. Both open the PS3's own keyboard.

# 5.39 test evidence

**5.39 has not run on a console yet.** These things differ from 5.38: the part of the program that decides which places stay in memory, the part that handles Cross in scrolls and books, one condition in an AURA script, and three scripts and two text files of the inventory (companions drink). All other files of the game are the same, except the table that belongs to the program, the inventory's checksum file and the version number. For everything else the reports of 5.37 and 5.38 still hold (`outputs/OpenMW-5.37/Tests.md`, `outputs/OpenMW-5.38/Tests.md`). They are not repeated here.

The kinds of evidence are kept apart:

* **Physical PS3:** logs of your console, from versions before this one.
* **RPCS3:** the real program with the real game files in the PS3 emulator on a PC, played by scripts. Its frame times and memory figures only compare with other emulator runs.
* **Checks on the PC:** a part of the program tried on its own, and files compared with each other.

[Test-results.json](Test-results.json) lists every run with its settings, its memory figures and any problem in its log.

## Physical PS3: the fault

From logs I already had. A place counts as stuck when somebody in it carries a script that only a mod's main script attaches.

| Session | Version | Stuck places | Objects in them | Objects loaded in all | Share, median |
| --- | --- | ---: | ---: | ---: | ---: |
| 21 December, 15:01, about an hour | 5.28 | 22 to 29 | 4,881 to 6,662 | 9,602 to 21,651 | 50 % |
| 21 December, 18:13 | 5.31 | 23 to 29 | 5,094 to 6,662 | 11,621 to 15,891 | 44 % |
| 21 December, 18:35 | 5.32 | 26 | 5,903 | 11,143 to 12,642 | 53 % |
| 21 December, 21:32 | 5.34 | 27 to 28 | 6,244 to 6,412 | 10,767 to 13,166 | 57 % |

The times are when the logs were copied. The logs do not name the script. One of the stuck places is the cave Zainsipilu. NPC Schedule does not touch caves, and the boats were not in the package yet when it first showed up. That leaves AURA's script, probably from a time when a taunt option was on. That is a conclusion, not a measurement.

## RPCS3: two hours of 5.38

One run of 130 minutes with 40 round trips (`soak-long`): 1080p frame packing, your console's settings, all three mods on. It went to the end without a crash or an error of its own.

| Minute | Places loaded | Objects in them | Stuck places | Objects in the stuck places | Free memory, MiB |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 47 | 8,417 | 0 | 0 | 54.1 |
| 3 | 32 | 6,317 | 3 | 576 | 42.5 |
| 18 | 31 | 5,762 | 3 | 578 | 39.7 |
| 27 | 42 | 8,323 | 13 | 3,107 | 37.1 |
| 37 | 53 | 11,308 | 24 | 5,776 | 31.8 |
| 61 | 52 | 11,052 | 24 | 5,875 | 32.2 |
| 87 | 54 | 11,206 | 24 | 5,813 | 30.6 |
| 130 | 53 | 10,963 | 24 | 5,704 | 31.9 |

The figures were taken at the same dock at the end of each trip. The least free memory in the whole run was 24.8 MiB. In the second hour the free memory fell by less than 0.1 MiB per trip. What is in use right after a save has been loaded stayed at 44 to 45 MiB from the 14th trip on. So the program itself does not lose memory. What fills it up in the first 40 minutes is the stuck places.

Free memory in the emulator is higher than on your console. Only compare these figures with each other.

## RPCS3: the same program with the correction on and off

A save made after about an hour of the two-hour run was loaded twice: once with the correction (`stuck-on`) and once with the switch file `park-schedule-off`, which is the behavior of 5.38 (`stuck-off`). Same program, same steps, same settings.

| When | Free memory with 5.39, MiB | With 5.38's behavior | Difference | Places loaded, 5.39 / 5.38 | Objects in them, 5.39 / 5.38 |
| --- | ---: | ---: | ---: | --- | --- |
| Right after loading the save | 45.0 | 40.1 | +4.9 | 32 / 53 | 6,197 / 11,263 |
| Some minutes later | 47.7 | 42.0 | +5.7 | 15 / 33 | 2,791 / 7,334 |
| After three towns | 45.6 | 38.8 | +6.8 | 15 / 33 | 2,791 / 7,334 |
| After another save and load | 50.5 | 45.3 | +5.2 | 39 / 33 | 7,180 / 7,504 |
| Least in the whole run | 42.3 | 35.8 | +6.4 | | |

With 5.38's behavior 21 places with 5,302 objects were stuck because of NPC Schedule's script. With the correction 3 places with 759 objects were left, where that script holds data on somebody. The log of the corrected run says that 63 helper scripts were dropped in 21 places. Right after another save and load the surroundings had just been loaded in both runs, so the number of places in that row says nothing about the correction.

## RPCS3: do people still go home and come back?

These runs used the versions of NPC Schedule and AURA that are in the package.

**One night on the clock, as on your console** (`clock-on`, `dawn-on`). The game followed the PS3's clock, which was set to shortly before 23:00 and then to shortly before 6:00. In between your character went to other towns and back, and the game was saved and loaded twice.

| When | Balmora: people there | Ald-ruhn: people there |
| --- | --- | --- |
| Before 23:00 | 16 of 17 | 24 of 26 |
| Shortly after 23:00 | 10 of 17, three of them on the way home | 19 of 26, one of them on the way |
| After a trip away, a save and a load | 6 of 17, two in the inn | 19 of 26, one of them still on the way |
| After 6:00 | 15 of 17, one was being moved at that moment | 24 of 26 |

One person in Balmora and two in Ald-ruhn are hidden by the game itself, day and night. Guards do not go home. The mod handled 21 people that night in the two towns and in Sadrith Mora. In the save from the night every one of the 21 holds data, so their places stayed in memory, as they should. After 6:00 all 21 were sent back. Eight had arrived when the run ended, the others were on their way or in a town I had left.

**Two nights with the game's own clock** (`folk-on`). Here a script set the hour. Balmora, Ald-ruhn and Gnaar Mok, with a trip away and a save and load in the first night.

| When | Balmora: people there | Ald-ruhn | Gnaar Mok |
| --- | --- | --- | --- |
| First day | 16 of 17 | 24 of 26 | 6 of 15 |
| First night | 12 of 17, five of them on the way home | 19 of 26, one on the way | 3 of 15 |
| Second day | 16 of 17 | 24 of 26 | 6 of 15 |
| Second night | 12 of 17, six on the way | 22 of 26, three on the way | not visited |
| Second morning | not visited | 24 of 26 | not visited |

The mod's own log counts 37 people sent home in the two nights and 37 sent back in the mornings. In Gnaar Mok nine people are hidden by the game itself.

**AURA's script with a taunt option on** (`taunts539`). Balmora and Ald-ruhn, a trip away, and both towns again.

| | Balmora: people with the script | Ald-ruhn |
| --- | ---: | ---: |
| First visit | 10 | 7 |
| Second visit | 5 | 8 |

In between, 17 scripts were dropped in four places, and the places left memory. On the way back the people near me got the script again. The first figure for Balmora is higher because the run starts in another part of that town. There was no problem in the log.

## RPCS3: a companion with a strength curse, and potions

The test guard got *Dread Curse: Strength* twenty times, your character three times. Both had some strength missing, so the figures show who drank.

| Run | Scripts | What was pressed | Your strength | The guard's strength | His load / capacity | Does he follow? |
| --- | --- | --- | --- | --- | --- | --- |
| `cursed539` | 5.38 | before the curse | | 100 | 71 / 500 | yes |
| `cursed539` | 5.38 | after the curse | | 0 | 71 / 0 | no |
| `cured539` | 5.38 | R3 on a potion in his pack | 15 → **35** | 0 → 0 | 71 / 0 | no |
| `cured539` | 5.38 | he drinks two himself (by a script) | 35 | 0 → 20 → 40 | 71 / 200 | yes |
| `drink539` | **5.39** | DualShock 3: R3 on two potions and one food | 15 → 15 | 0 → **40** | 41 / 200 | yes |
| `drinkhand539` | **5.39** | wand: Square on one potion and one food | 13 → 13 | 0 → **20** | 43 / 100 | yes |
| `drinkdpad539` | **5.39** | potion selected with the D-pad, wand pointing elsewhere: Square twice | 12 → 12 | 0 → **40** | 43 / 200 | not looked at |

In the 5.39 runs a shirt used in his pack still went to your character (R3) or into the hand (Square), Square on the bottles still picked them up, and T on the potion still asked how many to pick up. There was no problem in the logs. One small thing: after two of six potions had been drunk, the small description box still said (6) until something else was selected. The list and the weights were right.

## RPCS3: Cross in scrolls and books

A scroll and a book lay on the dock and were opened as in the game. The pointer of the wand stood in the middle of the page. "Taken" means that it was in the pack afterwards.

| Pressed | 5.39 | 5.39 with `reading-cross-original` |
| --- | --- | --- |
| Wand: Cross in a scroll | taken, window closed | nothing, still open |
| Wand: Cross in a book | taken, window closed | nothing, still open |
| Navigation: Cross in a book | taken, window closed | nothing, still open |
| Wand: T in a scroll | nothing, still open | nothing, still open |
| Wand: Circle in a scroll | closed, not taken | closed, not taken |
| Wand: Cross in a scroll of your own | nothing, still open | nothing, still open |
| DualShock 3: Cross in a scroll, no pointer | taken, window closed | not tried |
| DualShock 3: Cross in a scroll, pointer on the page | taken, window closed | not tried |
| DualShock 3: Cross with the pointer on Next in a book | next page, not taken | not tried |

The right column shows how it was in 5.38, but on the new program. Runs: `readhand539`, `readpad539`, `readorig2`. An earlier run with the switch file (`readorig539`) only counts for the scroll: it stayed open, so the books of the test could not be opened. The wand's pointer cannot be moved in the emulator, so a wand pointing right at Close or Next was not tried. The program decides that in the same place for both.

## RPCS3: the rest of the game on the new program

| What was done | Steps | Pictures | Copied draws compared | Different | Least free system memory, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Boarding and leaving the boat five times, all views | 116 | 0 | 46 | 0 | 52.4 |
| Saving and loading at the helm, six times | 38 | 0 | 117 | 0 | 49.1 |
| Your own pack with the DualShock 3: use, drop, favorite, carry, sort, pointer, the other tabs | 85 | 14 | 0 | 0 | 54.4 |
| Your own pack and a chest with Move and Navigation | 106 | 8 | 0 | 0 | 52.1 |
| 1080p 3D, frame packing (24 pictures a second), set up like the console | 34 | 13 | 89 | 0 | 54.0 |

No fault in any of these logs.

**The inventory, step by step against 5.38.** The same 106 steps with Move and Navigation as with 5.38 (`hand539`) left the same 254 written-down states: what lies in which window, what is picked up, what lies on the ground. With the DualShock 3 (`pack539`, 85 steps) 196 of 207 states are the same in every figure. The other eleven differ in the weight you carry after eating an ingredient, which the game decides with a roll of the dice, and in the pointer's place by 3 pixels.

**Speed.** The same boat test (116 steps) with 5.38 and with 5.39. The PC was not free in that night, another program ran beside the emulator, so its load stands beside each run:

| Version | How busy the PC was | Time per frame in the emulator | Run |
| --- | ---: | ---: | --- |
| 5.38 | 21 % | 116 ms | `boardold539` |
| 5.39 | 51 % | 144 ms | `boardnew539` |
| 5.39 | 68 % | 159 ms | `boardnew2` |
| 5.38 | 84 % | 175 ms | `boardold2` |

The time follows the load of the PC, not the version. So nothing here says that 5.39 is slower or faster than 5.38. Each figure is the mean of the first 600 frames that took more than 50 ms, which is nearly every frame in this test. These are times of an emulator and no statement about your console's frame rate.

## Checks on the PC

* The changed function and the old one were taken out of the real source files and given six saves: four from the two-hour run (297 places each) and two of your own from 7 December (265 places each). In the test saves 25 places had to stay before, and 4 have to now. In three of these somebody's script holds data, in the fourth the boat's wave makers do. In your saves it was 7 places before and 1 now. The dropped scripts are the only difference, every other byte stayed the same. With `park-schedule-off` the results equal 5.38's byte for byte. Twelve made-up cases (data, timers, another mod's script, damaged data) came out right as well.
* The finished package was unpacked and compared with 5.38 file by file: 1,217 files, 10 different. These are the program, the table that belongs to it, the version number, the AURA script, and six files of the inventory: three scripts, the English and Russian texts, and its list of files.

## Not tested

* Anything on a console.
* A real wand that points right at Close, Next or the scroll bar while you press Cross. The emulator's wand cannot be moved. With the DualShock 3's pointer I tried Next, but not Close or the scroll bar.
* Taking a scroll or book that belongs to somebody with Cross. The program uses the same function as the "Take" picture, so it should count as theft in the same way. I read that, I did not play it.
* Potions and food for other companions than the test guard, creatures among them.
* Trading with a merchant with the changed inventory scripts. The change only does something in a companion's pack. I read that, I did not play it.
* Split screen and arriving in Vivec with 5.39. Both were tested with 5.37.
* Potions in a companion's pack with "PS3 button layout" switched off. The scripts then go the old way for everything. I read that, I did not play it.
* A potion for a companion on a save in which the companion was cursed on your console.
* A DualShock 3 switched on beside the wand. The emulator has no third gamepad for it.
* These display settings with 5.39: 1080p; 1080p 3D, over-under; 1080p 3D, side by side; 720p 3D, side by side; 720p 3D, frame packing (30 pictures a second). The program of 5.37 and 5.38 ran in all of them without a fault, and 5.39 draws with the same code.
* Two hours of 5.39 in one go. The two-hour run was made with 5.38.

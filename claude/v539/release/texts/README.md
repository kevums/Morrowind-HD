# Morrowind HD 5.39 for PS3

This is a hardware test update for **OMWP00010**. Install it over 5.38 or any earlier version. It includes the ESP. Keep a backup of your saves and of the PKG you use now. No console settings or save formats change.

It is 5.38 with three changes: places you have left no longer stay in memory for good, a companion can drink the potions in their own pack, and Cross takes the scroll or book you have open. All other files are the same. It was tested on a PC in the RPCS3 emulator. **It has not run on a console yet.** The [test results](Tests.md) say what was tested and how.

## What is new in 5.39

**Places you have left no longer stay in memory for good**

The game takes a place out of memory once you are far enough away. Three mods could keep it from doing that, because they attach a small helper script to people:

* NPC Schedule, to everybody it sends home at night or in bad weather
* the boats, to everybody near a boat under way
* AURA, to everybody near you while a taunt option is on

The game kept every place loaded in which somebody carried such a script. Most of these scripts are never taken off again, and a save remembers them, so the places were back right after loading.

Your console logs show it. In the long session with 5.28 on 21 December, 22 to 29 places with 4,900 to 6,700 objects were stuck from start to end. That was about half of everything loaded. The logs do not say whose script it was in each place. In a two-hour test of 5.38 on the PC it was 3 places for the first 18 minutes. Twenty minutes later it was 24, and it stayed at 19 to 26 until the end.

Now the game takes such a place out of memory too, unless the script holds something the mod still needs. That is the case while NPC Schedule has somebody on the way home, at home, or on the way back. The mods attach the script again when they need to.

In the emulator this gave **5 to 7 MB more free memory** in a save from about an hour of play. A few minutes after loading it, 5.38's way kept 33 places with 7,300 objects in memory. Now it is 15 places with 2,800 objects. Three of these 15 still stay for good, because NPC Schedule keeps something there. Your console has much less free memory than the emulator, so the same gain counts for more there. How much it will be there, only a session on your console can show.

What you may notice: more free memory in long sessions, so scenery should go missing less often. **Nothing should look or play differently.** People still go home at 23:00 and are back after 6:00.

The new switch file `park-schedule-off` brings the old behavior back. See [Switch files](#switch-files).

The log your console writes now also says which script still keeps places in memory, so the next session will show whether anything is left to do.

**A companion can drink the potions in their own pack**

Until now "Use" always meant you. If you pressed R3 on a potion in a companion's pack, your own character drank it. So there was no way to help a companion who had lost their strength to a curse.

Now a potion or food that you use in a companion's pack is for the companion:

* **DualShock 3:** select it and press R3.
* **Move:** point at it, or select it with the D-pad, and press Square. T still picks it up.

A message says who drank or ate what. The small description box keeps the old number until you select something else, the list beside it is right. Everything else you use in their pack is still for you, clothes and weapons included. With **PS3 button layout** switched off (Mod Config, Inventory Extender Redone settings, Keybinds) potions and food are for you as well, as before.

If the share window shows something like "71/0", the companion has no strength left. Then they cannot carry anything and stay where they are. The curse *Dread Curse: Strength* does that, and it does not wear off. Put Restore Strength potions into their pack and let them drink. Each one brings part of the strength back, and they walk again as soon as they can carry what they have.

**Cross takes the scroll or book you have open**

The bar at the bottom says "Take" beside Cross. With the wand, though, Cross only clicked where you pointed, so you had to move to the small "Take" picture first. Now Cross takes the scroll or book wherever you point. The same goes for Cross on the Navigation controller, and for a DualShock 3 while its pointer can be seen.

* If you point right at Close, at Next or Prev in a book, or at the scroll bar, Cross presses that, as before.
* T and the Move button still click where you point.
* Taking something that belongs to somebody is theft, as always. So in a shop, close a book with Circle, and point right at Next to turn the page.

The new switch file `reading-cross-original` brings the old behavior back.

{REST}

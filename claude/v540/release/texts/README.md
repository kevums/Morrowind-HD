# Morrowind HD 5.40 for PS3

This is a hardware test update for **OMWP00010**. Install it over 5.39 or any earlier version. It includes the ESP. Keep a backup of your saves and of the PKG you use now. No console settings or save formats change.

It is 5.39 with three changes: a button that brings your boats back to their docks, storage chests that stay with their boats, and the correction of a fault that could crash the game. All other files are the same. It was tested on a PC in the RPCS3 emulator. **It has not run on a console yet.** The [test results](Tests.md) say what was tested and how.

## What is new in 5.40

**A button that brings your boats back to their docks**

A boat stays where you leave it, in your saves as well. Nothing sends it home by itself, neither time nor an event. Now you can do it:

1. Press START and open **Mod Config**.
2. Go to **Watercraft settings**, near the end of the list. If you press up on the D-pad at the top of the list, you get to the end.
3. Point at **Reset boat positions** and press Cross. With the DualShock 3 you move the pointer with the left stick.

Every boat goes back to its [home dock](#find-a-boat), with its lanterns, its storage chests and everything in them. This works from anywhere in the game. A line below the button says which boats were moved.

* A boat that you steer or stand on stays where it is. The same goes for a boat whose place at the dock you are standing in. Take a few steps away and press the button again.
* Companions do not travel with the boat. They stay where they are and follow you again.

**Storage chests stay with their boats**

In 5.31 to 5.39 a boat could lose its chests. It happened when you loaded a save while you were far away from the boat. On your next visit the boat got a second set of chests, all empty, in exactly the same places. **Nothing was deleted.** Your things were still in the old chests, but those stayed behind when you rowed away. In a two-hour test of 5.38 on the PC the skiff at Ebonheart ended up with ten chests instead of five.

Now the chests stay with their boat, however often you load. If your save already has a second set, the game puts the two together when you come near: everything in a forgotten chest moves into the same chest of the boat, and the empty one disappears. If a boat has left a chest behind somewhere, the chest stays there and you can open it. As soon as the boat is back beside it, for example after **Reset boat positions**, the things move over. The lanterns had the same fault, and that is corrected too.

The new switch file `boat-storage-original` brings the old handling back.

**A crash that could come minutes after its cause**

Some objects have a small script that runs all the time while you are near them. The game stops it when you leave the place. Once you are far enough away, it takes the whole place out of memory.

A mod can put an object into a place you have just left. The game then started the object's script again, and the script went on running after the place was out of memory. From then on it worked on memory that belonged to something else. That could crash the game minutes later, in a quite different spot. One of my test runs in the emulator crashed that way.

I found it with the lanterns of the boats, which are put in place at nightfall. It could happen like this:

1. You had been near a boat with a lantern. The boats at Dagon Fel, Ebonheart, Gnaar Mok and Sadrith Mora all have one.
2. After that, the game's own clock passed 20:00 while you were not right at the boat. For example, you rested in an inn at the port, or you took a ship from there and arrived after dark.
3. Then you were far from the boat, without having passed it again.

The lanterns can do this in every version with the boats, 5.31 to 5.39. The gap itself is older, but I found nothing in the game's own files that would trigger it far away from you. The logs of your console that I have, up to 5.35, do not show it.

Now these scripts stop before a place leaves memory, and they start again when you come back. If you switched the lanterns off because of this, you can switch them on again (boat menu, Lighting).

The new switch file `park-scripts-kept` brings the old behavior back, and the crash with it. It is only there for comparisons. See [Switch files](#switch-files).

{REST}

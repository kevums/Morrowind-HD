**The owner's words (newest first)**

- "well no go ahead and do the two hour soak and trial of the low memory but stop after 5.37" and, just before, "pause after completing 5.37". So: 5.37 with the soak and the low-memory trial, then stop. Nothing of 5.38 or the older plan items is started without a new go.
- About 13:21: "1. i cant share with companions in the new inventory interface, as when i drag n drop an item it dissappears..maybe bc they are using the old one? 2. i need for the functionality of the new inventory interface to all be mapped appropriately, as pressing square no longer takes all items".

**Three faults of the new inventory in 5.36**

1. Companions (RPCS3, run `share-0`, link `count536a`): the player's side was the mod's window, the companion's side the game's own, because the port makes that window on demand and the Lua window list never heard of it. The two do not share a carried item. Over the old window the icon is not drawn; Cross beside it drops the item on the ground at the player's feet (Colovian Fur Helm, Common Pants: seen lying there). Nothing was destroyed.
2. Square: the mod's own defaults (Square = pick up, take all only on R3, which a Move + Navigation player does not have). Console logs show the owner plays with that profile (`move_game_sample ... profile=1 ... nav=1` in every pull looked at).
3. Found on the way (RPCS3, `uses-536b`): with the D-pad, Cross did nothing in these windows unless the pointer rested on the list.

**The game's own menus as the reference** (RPCS3, run `own-1`, 40 steps, 0 problems): they begin on the chest's, merchant's and companion's side; Cross takes, puts, buys, sells, gives; Square empties a chest from both sides and makes the offer at a merchant; Square drops in the own pack. 5.36's README is wrong about the merchant's side and says too little about companions: to be corrected in 5.37's.

**Built so far for 5.37**

- `claude-windows-v537-a` (member 56, object `6134a67b...`, takes the place of `claude-windows-v536-a`, whose object came back first): the companion's window is known to the scripts before it exists, can be switched off, and its Close button leaves as Circle does (a companion who would lose asks first); Circle closes a count prompt or puts a carried item back before it closes the window. Way back: file `config/companion-window-original`.
- Test link `share537a` = 5.36's units with this one and the three small-map units.
- Next: the mod's scripts (`claude/v537/mods/`): one table for actions and hint bar.

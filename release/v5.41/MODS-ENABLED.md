# Morrowind HD 5.41 – Mods Enabled restoration kit

The original standalone 5.41 PKG ships the Held Light Boost and MorrowRead overlay directories. The companion Mod Ready PKG also includes the first-party MorrowRead.esp. Other Mod Config entries can appear in the menu while their files are missing. The restoration set carries the same MorrowRead plugin for users of the original PKG. Some features, such as the modern gamepad interface, are implemented in the engine.

This kit stages the exact 5.41 mod overlays from a complete local 5.41 title backup. It covers Patch for Purists, Morrowind Optimization Patch and Project Atlas, sky and weather overlays, Glow in the Dahrk, NPC Schedule, Sitting on Chairs, Watercraft, Inventory Extender Redone, official plugins, and the other files listed in the inventory.

## Restore the overlays

1. Install the standalone or Mod Ready 5.41 PKG and add your own GOTY Data Files.
2. Extract this kit into one directory. Find a complete local 5.41 backup whose title folder contains USRDIR. The standalone GitHub installer alone cannot supply the overlay files.
3. Open a terminal in the kit directory and run the following with Python 3.11 or newer. Choose a new output directory.

```text
python stage_local_overlays.py <local-5.41-title-backup> <new-overlay-output>
```

4. Copy the staged USRDIR into the installed OMWP00010 title, merging directories. Keep your existing saves and make a backup before updating an installed title.
5. Restart the game. Open **Mod Config** and enable the entries you want if your saved settings have them disabled.

The script checks matching versions file by file. The kit contains a script and checksums. Game data, cinematics and mod assets come from the local backup or your own installation.

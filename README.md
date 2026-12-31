![Morrowind HD for PlayStation 3](ICONS/rolling/PIC1.PNG)

# Morrowind HD

Morrowind HD brings the OpenMW engine to PlayStation 3 for owners of *The Elder Scrolls III: Morrowind Game of the Year Edition*. Version 5.41 is a standalone installation of the PS3 runtime. It uses the 5.40 executable and adds MorrowRead controls and book geometry fixes. The project is an independent fan port.

## Install and launch

1. Download **Morrowind-HD-PS3-v5.41.pkg** from the [5.41 release](../../releases/tag/v5.41). Back up existing saves and settings before installing over an older copy.
2. Install the PKG with Package Manager on a PS3 set up for homebrew. The title ID is **OMWP00010**.
3. Copy the **contents** of the PC GOTY installation's **Data Files** directory to the console directory below. Preserve its layout and names. You should see the six master and archive files immediately inside **content**, alongside any other original Data Files directories.
4. If you want the original cinematics, copy your PC installation's **Video** folder into **media**, beside **content** under the paths shown below.
5. Start **Morrowind HD** from the XMB. Start in 2D with a DualShock 3 for the initial launch check. If an existing save expects additional plugins, restore the matching mods before loading it.

```text
/dev_hdd0/game/OMWP00010/USRDIR/userdata/openmw/owned-goty-v1/
  content/
    Morrowind.esm
    Morrowind.bsa
    Tribunal.esm
    Tribunal.bsa
    Bloodmoon.esm
    Bloodmoon.bsa
  media/
    Video/
```

The PKG supplies the engine, runtime resources, starter settings and the owned-data configuration. The release includes a manifest for the optional overlays used in the original local build. Those overlays include game-derived art, meshes, textures and plugins, and some come from separately licensed mods. The standalone PKG ships Held Light Boost and MorrowRead overlay files. To restore the full prior mod selection from a local 5.41 backup, follow the [Mods Enabled instructions](release/v5.41/MODS-ENABLED.md). Treat the original full-install PKG and ISO as local backups because they contain the owned content and console profile.

## What the port does

| Area | Capabilities |
| --- | --- |
| Rendering | PS3-native renderer work covers RSX drawing, terrain and distant scenery, water, sky and weather, dynamic lights, visibility, and resource streaming. Video controls expose PS3 display profiles and stereoscopic modes. |
| Controls and interface | DualShock 3 menus and button hints, inventory navigation, and PlayStation Move input. Move + Navigation and Two Move have separate control schemes. |
| Audio and dialogue | Outdoor audio and interior-weather support, mic input, and optional PlayStation Real interaction. The companion experience supports typed or spoken interactions and optional NPC jobs. Standard game dialogue and services are available through the main game. |
| Reading | MorrowRead displays locally supplied EPUBs as a held book. It has one- and two-page layouts, seated reading, page-turn controls, and camera options. In 5.41 opening the book preserves heading, R3 toggles standing look with the right stick on DualShock 3, and revised page edges reduce stereo seams. |
| Mods | Mod Config controls PS3 UI and gameplay options and discovers installed overlays. The optional collection adds optimization meshes, window lighting, weather, NPC routines, seating, official plugins, Inventory Extender Redone, and Watercraft. The PS3 adaptations include controller inventory navigation, companion item transfer, rowing and boat views, persistent boat storage, and a dock reset. |
| Multiplayer | Separate TES3MP and split-screen work is documented in the guide. Modes depend on the installed build and session setup. |

## Guides and project records

- [Mod and feature guide (HTML)](guide/Morrowind-HD-PS3-Mod-and-Feature-Guide.html)
- [Mod and feature guide (PDF)](guide/Morrowind-HD-PS3-Mod-and-Feature-Guide.pdf)
- [PlayStation Real 5.39 for Windows](guide/PlayStation-Real-5.39-Windows.md)
- [5.41 MorrowRead release notes](guide/5.41-MorrowRead.md)
- [Upstream and mod credits](CREDITS.md)
- [Version notes through 5.41](guide/version-notes/README.md)
- [Earlier port milestones and development notes](PORT-HISTORY.md)

The HTML and PDF preserve the original guide. Their installer examples and bundled-mod list describe an earlier local release. Use the placement and package instructions above for this repository.

## Verification

RPCS3 installed the standalone 5.41 PKG and reached the main menu with the owner-supplied GOTY data. The package was also verified file by file. Physical PS3 and extended gameplay testing remain pending. [Release verification](release/v5.41/README.md)

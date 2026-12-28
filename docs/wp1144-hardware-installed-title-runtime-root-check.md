# WP1144 v1.86 physical PS3 check

This is the one hardware package for the installed-title runtime-root fix:

`artifacts/updates/wp1144-v1.86-installed-title-runtime-root-hardware/openmw-ps3-wp1144-v1.86-installed-title-runtime-root-hardware-update.gnpdrm.pkg`

- Bytes: `26476256`
- SHA256: `2fcd64e7dac0a13f16afa76dd936f8c0bb369e245f39bf1bf1238f59af0ac62c`
- Title ID: `OMWP00010`
- Version: `01.86`

The previously installed WP620 owner-content supplement remains required. Do not
reinstall it if it is still present. This update deliberately contains no Bethesda
game-data files; it reads the owner's installed `Morrowind.esm` and assets from the
same `OMWP00010` title directory.

## Test

1. Install the v1.86 update over the existing `OMWP00010` installation.
2. Launch it once.
3. If the authentic Morrowind/OpenMW title menu appears, choose **Load**, then the
   bundled **Autosave**. The intended loaded cell is **Unknown Shipwreck, Cabin**.
4. Report the furthest boundary reached: returned to XMB, title menu visible, save
   listed, loading screen visible, or cabin geometry visible.

Do not test Multiplayer in this iteration. TES3MP is not compiled into this image;
the purpose is to clear base single-player startup first.

## If it still returns to XMB

Collect these files after that single launch:

- `/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp954_parse_options_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp954_defaults_settings_trace.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp954_exception.txt`
- `/dev_hdd0/tmp/openmw-wp954.log`

The new WP1143 trace is the decisive one. It records whether the physical console
can read `defaults.bin`, `openmw.cfg`, the resources version, and `Morrowind.esm`
from `/dev_hdd0/game/OMWP00010/USRDIR` before OpenMW parses its options.

RPCS3 accepted this exact EBOOT and runtime root, loaded `Morrowind.esm`, reached
the engine loop, and emitted zero fatal lines. That is emulator implementation
evidence, not a physical-success claim; the physical result remains pending.

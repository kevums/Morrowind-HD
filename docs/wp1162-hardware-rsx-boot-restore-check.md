# WP1162 v1.95 physical PS3 check

Install this update over the existing `OMWP00010` title:

`artifacts/updates/wp1162-v1.95-rsx-boot-restore-hardware/openmw-ps3-wp1162-v1.95-rsx-boot-restore-hardware-update.gnpdrm.pkg`

- XMB title: `OpenMW PS3 WP1162 RSX BOOT RESTORE`
- Version: `01.95`
- Bytes: `26,477,600`
- SHA-256: `832a531d6f9c9d9a408c569bc075a65310976de47b119c7546807235822141cd`

It uses the Morrowind data already installed under `OMWP00010`; it contains no
Bethesda game data. It is single-player only and includes all four supplied
XMB media files.

Launch once. If the authentic Morrowind menu appears, select **Load**, choose
the supplied autosave, and report whether `Unknown Shipwreck, Cabin` appears
and remains running. If it returns to XMB, do not repeatedly relaunch it.

After either outcome, return this one file:

`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

Its first record begins with
`OPENMW_PS3_PREGAME_GATE schema=2 build=1161`. On a display failure it now
contains `display_stage`, `native_result`, `command_bytes`, and `host_bytes`.

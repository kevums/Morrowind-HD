# WP1184 current-renderer hardware check

Install the finalized `02.02` update over the existing `OMWP00010` title. Do
not uninstall the title first: this update intentionally relies on the owner's
already-installed Morrowind content. The package contains no Bethesda data and
no save files, so it does not replace the installed save directory.

Package:

`artifacts/updates/wp1184-v2.02-current-renderer-hardware-save-safe/openmw-ps3-wp1184-v2.02-current-renderer-hardware-save-safe-update.gnpdrm.pkg`

Expected SHA-256:

`4f4dabf4aa901ff823babfb9b979c98d70c6ff61c59ef3ad49a59885dc2a9d73`

After installation, launch OpenMW and select New Game from the authentic title
menu. The canonical controller route is armed. Let it traverse character
creation and reach the post-chargen exterior/UI checkpoint before judging the
renderer.

Record these observations:

1. Does land render continuously alongside water after leaving the office?
2. Are nearby buildings, trees, rocks, and farther structures present without
   severe popping or horizontal frame discontinuities?
3. Does water retain depth occlusion and alpha blending instead of covering
   foreground land or objects?
4. Are there pale or flat-blue openings at the far horizon or between distant
   structures? Photograph the camera direction if so.
5. Does the title remain responsive through the automatic inventory open/close
   checkpoint?

If practical, retrieve these files after the run:

- `/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_complete.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_readback.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1182_post_chargen_visible_ui_frame.ppm`
- `/dev_hdd0/game/OMWP00010/USRDIR/config/openmw/openmw.log`

RPCS3 evidence is not physical-hardware proof. The package report therefore
keeps `physical_hardware_result` pending until this check is returned.

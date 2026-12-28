# WP1164 v1.96 physical single-player check

Install the WP1164 v1.96 update over title `OMWP00010` and launch it once.
This package does not contain Bethesda game data; it uses the already
installed owner content.

The OpenMW loading screens and main menu should be the first interactive UI.
If the menu appears, choose **Load**, then the supplied **Autosave**. Report
whether `Unknown Shipwreck, Cabin` appears and whether the process remains
running.

If the process returns to XMB, do not repeatedly relaunch it. Return only:

`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

Its first record begins with
`OPENMW_PS3_PREGAME_GATE schema=3 build=1163`. It includes the advisory video
confirmation values plus the exact later display failure stage, if any.

Do not test TES3MP in this iteration.

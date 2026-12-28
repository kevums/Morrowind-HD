# WP1160 v1.94 physical PS3 check

Install the update titled `OpenMW PS3 WP1160 PREGAME GATE` over the existing
`OMWP00010` installation. It uses the already installed owner-provided
Morrowind content and does not contain Bethesda game data.

Launch it once. If the authentic OpenMW menu appears, select **Load** and load
the supplied autosave. Record whether the menu or cabin is visible and whether
the process remains running or returns to XMB.

After the run, return only:

`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

The expected first record begins with
`OPENMW_PS3_PREGAME_GATE schema=1 build=1159 phase=`. The phase and predicate
values are the diagnostic result. Engine records following it prove that the
pregame gate was crossed.

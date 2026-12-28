# WP1158 v1.93 physical PS3 check

Install the update package titled `OpenMW PS3 WP1158 CLOSE TRACE` over the
existing `OMWP00010` installation. The package does not contain Morrowind data;
it uses the already installed owner-provided base game content.

Launch it once. If the authentic OpenMW title menu appears, choose **Load** and
load the supplied autosave. Record exactly what is visible and whether the
application remains running or returns to XMB.

After the run, return only this file if it exists:

`/dev_hdd0/tmp/openmw_ps3_wp1143_installed_runtime_root.txt`

The expected first line begins with
`OPENMW_PS3_INSTALLED_RUNTIME_ROOT schema=7 build=1157 fclose_flush_only=1`.
Do not spend time collecting older OpenMW text files for this iteration.

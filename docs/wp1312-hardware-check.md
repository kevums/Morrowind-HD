# WP1312 v2.37: controller timeout recovery test

Install `openmw-ps3-wp1312-v2.37-controller-reconnect-menu-save-safe-update.gnpdrm.pkg`
over the existing OpenMW PS3 installation. It starts at the main menu and uses
the new `OPENMWPS3-W1312` pre-game settings record. It includes no game-data
masters, archives or save fixture; keep the existing owned-content installation.

1. Confirm that the D-pad moves the menu selection and X opens Options.
2. Return to the menu and let the controller time out naturally.
3. Reconnect it with the PS button, then try the D-pad and X again.
4. Report whether both controls recover. If they do not, note whether the PS
   button/XMB still responds, and whether the controller uses USB or Bluetooth.

This build assigns a new SDL identity to every controller connection. The real
SDL core test reproduces a detached-handle failure in the old driver; all 11
candidate checks pass. The exact packaged executable also passed 29 RPCS3 menu
checks, including Options before and after a simulated disconnect/reconnect,
with all three masters/archives loaded and no fatal or allocation-failure lines.
A physical Bluetooth timeout is still awaiting this hardware test.

The build carries WP1311's nearby terrain-layer fixes. Defaults remain gamepad,
mono 720p, 4096-unit view distance, distant terrain and object paging off. Town
scenery residency and memory pressure remain unresolved; this is not a complete
gameplay or hardware frame-rate acceptance build.

Package size: **26,539,584 bytes**. SHA-256:
`3026bc7b806c0c31d0c2fe22898a16fe5a0a35c5297169295ad4583d43a12255`.

Diagnostic boot logs use `/dev_hdd0/tmp/openmw_ps3_w1312_*.txt` and
`/dev_hdd0/tmp/openmw_ps3_wp1312_*.txt`. Runtime evidence:
`reports/runtime/wp1312-hardware-menu-rpcs3-0002`; summaries:
`reports/input/wp1312-hardware-menu.json` and `wp1312-hardware-package.json`.
The initial test started inputs during loading and failed its menu sequence;
the repeat delayed inputs 30 seconds, retaining the same executable and gates.

# WP1353 v2.39 hardware update

Install `openmw-ps3-wp1353-v2.39-nearby-rendering-menu-save-safe-update.gnpdrm.pkg`
over the existing OpenMW PS3 title. Do not uninstall the title first. The title
ID remains `OMWP00010`; the update contains no game masters, archives or saves.
Your existing owned content and save files remain in place.

Launch OpenMW, allow it to reach the main menu, then use **Load** to open your
existing save. There is no automatic new game, save load or test-scene launch.
The fresh pre-game settings record is `OPENMWPS3-W1353`; prior settings records
are retained. Defaults are gamepad, 720p mono, a 4096-unit viewing distance,
weather fog, and distant terrain/object paging disabled.

This hardware update carries the accepted WP1350 game baseline, including:

* The retained controller disconnect/reconnect fix.
* Six MiB saved by the smaller Bullet contact pools with dynamic overflow.
* Completion of eligible nearby references beyond the old resident target.
* Reduced repeated idle residency scans and uniform-name allocation.
* The prior first-person, terrain-layer and global-map-copy fixes.

WP1351/WP1352's additional timing observers are not included. Existing absolute
diagnostic triggers are isolated under absent private `.w1353of` names so old
test files in an existing installation cannot activate them. The package
preserves all five executable code sections from WP1350; only fixed-length
startup, log, profile and diagnostic path strings change in the ELF.

Use the same save, location and camera direction when comparing performance.
Check menu input, nearby ground/buildings/actors/water, and your equipped weapon
and hand. Physical controller timeout recovery and hardware FPS still need
testing; this update is not acceptance of the final frame-rate targets or the
complete port. Nearby creature/enemy coverage still needs explicit evidence.

If boot or gameplay fails, retain matching logs from `/dev_hdd0/tmp/`:

* `openmw_ps3_w1353_*.txt`
* `openmw_ps3_wp1353_*.txt`

## Build and validation

The fresh WP1350 native audit passes 2,945 files and all 45 protected originals.
The hardware image independently reconstructs 152 string replacements, verifies
all five executable sections unchanged, and retains the inventory of 148
absolute probes. The stage contains 398 files and 63 directories, with the same
menu-first configuration and owned-content paths as WP1343.

* Production identity: `b837ca7845250b6a29ee10ce3f6d7a9526ef64a253b47deb8e39110ea9411735`
* Hardware linked ELF: `2d8c2847fcbb0e884a59b60feaa766a121f2caf5e01a166dd61ac476c7152a75`
* EBOOT: `74234e778680c2c3f5d8f0850f185320f033285b7d694a4e54b74fb997b1944b`
* Payload manifest: `74f276e65d3717110f4c4b45ff36f8c2cd4fc19aa714a57f9d8c3ea2ed11c181`

The exact hardware EBOOT passes all 36 menu/controller/upgrade-isolation checks
in a 134.414-second RPCS3 run. The test loads all three masters and BSAs,
retains title music, navigates Options before and after a simulated disconnect,
and stays at the menu even with legacy diagnostic files present. There are no
fatal or CELL_ENOMEM lines. All 398 package-source files and six owner files
remain unchanged. Options makes only the expected normalization and 720p
resolution write to the test copy of `settings.cfg`; the other 397 runtime
payloads are unchanged.

Runner 26336 / tool 3792 exits 0, restores existing input/configuration state,
removes its temporary controller profile and title junction, and releases the
shared lease. MAG is notified of closure. The inherited generic session gate
remains false in the raw result; all separately scoped main-menu checks pass.
Native audit 81109 and hardware finalization/isolation 98089 also exit 0.

Evidence: `reports/runtime/wp1353-hardware-menu-rpcs3-0001`, reviewed into
`reports/input/wp1353-hardware-menu.json`. Independent ELF string reconstruction
is recorded in `reports/renderer/wp1353-isolation-recheck.json`.
Packaging session 29008 exits 0. The finalized update is 26,580,944 bytes:

* File: `artifacts/updates/wp1353-v2.39-nearby-rendering-menu-save-safe/openmw-ps3-wp1353-v2.39-nearby-rendering-menu-save-safe-update.gnpdrm.pkg`
* SHA-256: `508f3160f7d1dd0fb3223c97659f01a38a535193ff9535e923afa2dd644468a5`

The final audit passes in `reports/input/wp1353-hardware-package.json`: raw
package contents, all 398 source and packaged payloads, title ID/version,
tested EBOOT identity, and absence of owner content, saves and private diagnostic
keys are verified. The final package retains the verified raw package size and
has its own recorded hash. This promotes the hardware delivery only. Production
source work continues from WP1350, not this image with isolated startup strings.

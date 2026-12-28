# WP1343 v2.38 hardware test

This update carries the accepted WP1342 nearby-rendering baseline, including
controller connection recovery, first-person depth handling, repeated primitive
validation and uniform-query optimizations, and the allocation-free RGBA global
map copy. No game-code sections change during hardware packaging.

Install the finalized `openmw-ps3-wp1343-v2.38-nearby-rendering-menu-save-safe-update.gnpdrm.pkg`
over the existing OpenMW PS3 installation. Start at the main menu, then load an
existing save manually. There is no automated new game, save load, exterior
fixture or forced stereo request. The package contains no owner masters,
archives or save files. An HDD reset that removed game content requires restoring
your owned Morrowind, Tribunal and Bloodmoon installation first.

Defaults remain gamepad, mono 720p, a 4096-unit viewing distance, standard weather
fog, and distant terrain/object paging disabled. The fresh pre-game settings
record is `OPENMWPS3-W1343`; existing settings records and saves are preserved.
Existing prototype limitations still apply, including incomplete nearby
residency, simple water and disabled shadow/navigation settings. This is not
hardware FPS acceptance or completion of the full port.

For comparison, use the same save, location and camera direction as the older
build. Check menu input, nearby buildings/ground/actors/water and the equipped
weapon/hand. The controller timeout fix is retained; physical Bluetooth timeout
recovery remains unverified. No additional answer to the prior pending test is
required before using this package.

After a failed boot or gameplay issue, retain all matching files from:

- `/dev_hdd0/tmp/openmw_ps3_w1343_*.txt`
- `/dev_hdd0/tmp/openmw_ps3_wp1343_*.txt`

Note which expected logs are absent. The unique startup logs separate this
launch from old tests without deleting the old evidence.

The production source baseline remains WP1342 (33 controlled game objects,
42 protected originals). Future native work starts from its identity, not this
string-isolated hardware image. WP1343 changes only startup/profile/log strings,
the package version and passive package label. All unshipped absolute diagnostic
probes are renamed to private `.w1343of` keys, which stay absent from the package.
The probe inventory now contains 148 entries, including WP1324's capture gate.

Validation: the same packaged EBOOT ran for 176.431 seconds in RPCS3. The
reviewed result passes 36 checks, including ordinary menu/title music, all
three masters and BSAs, Options before/after simulated reconnection, no forced
world/stereo entry, input/configuration restoration and owner-data integrity.
There are zero fatal or CELL_ENOMEM lines.

The initial all-bytes-unchanged audit correctly flagged the test copy of
`settings.cfg`: Options normalizes its mixed line endings to LF and appends
only the current 1280x720 resolution. A separate closed-evidence review checks
that exact transformation; all 398 package-source files, the other 397 runtime
files and all six owner files remain unchanged. The original failed audit is
preserved. The initial reviewer also rejected the mixed-line-ending conversion
until its exact bytes were checked. No game rebuild or repeated emulator run
was needed for this evidence-parser correction.

The copied runner also retained WP1312's unused fresh-profile preflight path.
Both that older path and the actual WP1343 path were absent; no profile was
replaced. The future runner now derives the path from the checked package
identity. Its executed version is retained in the closed evidence. This change
only corrects the host preflight guard, not the tested EBOOT or input sequence.

Evidence: `reports/runtime/wp1343-hardware-menu-rpcs3-0001`, reviewed by
`tools/assess_hardware_menu_wp1343.py` into `reports/input/wp1343-hardware-menu.json`.
The independent string-edit reconstruction is in
`reports/renderer/wp1343-isolation-recheck.json`. The fresh WP1342 native audit
rehashes 2,230 files and verifies all 42 restored originals, 585 imports and
zero inline savres branches. The five executable sections are unchanged by
WP1343; all 152 startup-string replacements preserve ELF size/layout.

Finalized package: **26,576,016 bytes**. SHA-256:
`92f923ca061708fefc0eae145e8e16750e36691f25a69df8339d6718738eab97`.

Raw PKG verification passes all 461 items (398 files, 63 directories), exact
EBOOT/config/icon identities and forbidden owner/save/diagnostic checks. The
packaged and source payloads rehash identically. Package summary:
`reports/input/wp1343-hardware-package.json`.

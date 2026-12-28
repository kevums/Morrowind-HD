# WP1440 hardware rollup: v2.67

The owner requested a hardware PKG containing all changes from this task.
This rollup combines WP1437 native cursors/text-only OSK/loading artwork,
WP1438 main menu and Lua Mod Config, and WP1439 draw-distance/fog/retry work.
TES3MP remains an explicitly disabled, incomplete entry.

The integration check found that the earlier UI compilation receipts used some
parked rendering headers instead of the retained hardware headers. The hardware
build therefore compiles all 19 selected units together against a consistent
candidate tree. It does not reuse the earlier UI objects across that mismatch.

Reproduce in WSL from the repository root:

```sh
python3 tools/compile_ui_streaming_wp1440.py
python3 tools/build_ui_streaming_hardware_wp1440.py
python3 tools/package_ui_streaming_wp1440.py
```

These tools create new artifact directories and refuse to overwrite completed
outputs. Production source files, objects, archives, and existing packages are
not replaced. The link reconstructs all five retained WP1436 archives and
requires an exact control executable before selecting the new objects. It
verifies archive member order/hashes, native imports, unchanged code during
runtime string isolation, and the absence of the rejected process-parameter
segment. The existing New Game/EPA and controller fixes remain inherited.

The package retains title ID OMWP00010 and advances its version to 02.67. It
contains 401 files: the retained update payload, 11 replacement splash images,
two additional menu resources, a new executable/SFO, and the passive build
marker. Existing installed game content remains required. No save fixture is
included. Input/display selection uses the fresh OPENMWPS3-W1440 profile.

Verification decrypts the raw PKG and compares every file with the staged
manifest, including the full wallpaper and menu resource bytes, then checks the
finalized installable header. The original WP1436 stage must remain unchanged.

Expected delivery directory:
`artifacts/updates/wp1440-v2.67-ui-streaming`

Install the `openmw-ps3-wp1440-v2.67-ui-streaming-update.gnpdrm.pkg` file.
`HARDWARE-TEST.txt` beside it describes menu, keyboard, wallpaper, repeated
door/area returns, stationary distance changes, and cursor checks. Delivery
verification is recorded in `reports/input/wp1440-hardware-package.json`.

No RPCS3 run is part of this work. Hardware appearance, gameplay reliability,
and performance await the owner's test; a successful build/package audit does
not establish those results.

## Completed delivery

All 19 unified consumers compiled successfully. The WP1436 control executable
reproduced exactly; the combined link passed the instruction, 585-import,
process-parameter and data-isolation checks. The completed native identity is
`artifacts/diagnostics/wp1440-ui-streaming-nativepack-v2/candidate-identity.json`.
The earlier v1 native directory is an interrupted intermediate, not a delivery.

The finalized package is 54,823,328 bytes. All 401 files and 68 directories were
verified, including full payload hashes. SHA-256:
`2f316da326989768f29abdce9fada5523eec5b22c4e9f93a0f07a1b26d4e3043`.

The final EBOOT SHA-256 is
`33c9f8c4aab992bccb170d32313b8c0fe2c0f434b5b0ec1491ae2c3b84506cbd`.
The package is ready for the requested hardware test; it has not been installed
or run by this task.

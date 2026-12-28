# Current PS3 baseline

The owner explicitly confirmed **wp1444-v2.71-traversal-r6** as the
**best working, authoritative baseline** on 2026-09-28. All future development,
regression comparisons and incremental updates start from this exact release.
This confirmation supersedes earlier provisional baseline selections.

> wp1444-v2.71-traversal-r6 is the best working absolute new baseline. note it.

Preserve the original r6 executable and resources, including the earlier
WP1441 UI/loading screens. The later r6-ui merge is excluded. The confirmation
is owner-provided working-release evidence; no new agent-run hardware test
or executable/package change was performed to record it.

- Title/version: `OMWP00010` / `02.71`.
- Package: `artifacts/baseline/wp1444-v2.71-traversal-r6/openmw-ps3-wp1444-v2.71-traversal-r6-baseline.gnpdrm.pkg`.
- Package bytes: `1154668528`.
- Package SHA256: `6aaaeb45a3e3d72d3ef5fb4d7f4d34150427e880a127da311aea577443c5cdb3`.
- EBOOT SHA256: `59f4e81e6c7506b746c0fff49f7d07b5637917166323e390fa76e6ae6bbf568d`.
- Native identity: `artifacts/diagnostics/wp1444-traversal-nativepack-v19/candidate-identity.json`.
- Identity SHA256: `fc288435f4ef0b338668c82b469535c40c800b75594cb782543c7a8db4904011`.

Use [config/current-baseline.json](../config/current-baseline.json) as the
machine-readable pointer. The full PKG contains all 401 unchanged original r6
runtime files, complete local GOTY data and all 17 original videos: 7,619 files
in total. No older base or content supplement is required. It contains no
gameplay saves or saved controller/display profiles; managed settings defaults
match the original r6 update. [Installation and verification](wp1444-r6-standalone-baseline.md).

Future work starts from `wp1444-traversal-nativepack-v19`, source/object sets
v16 and radial fog v2, corresponding to source checkpoint `f30a3ce6`.
Preserve the WP1441 UI/loading screens and WP1444 streaming, fog, water and
buffer changes. Exclude the later Video-menu, deferred Exit, save-preview and
recovery changes from r6-ui. Root production sources remain parked at an older
checkpoint and must not be built directly and mistaken for this baseline.

Original r6 still has the owner-reported **frame-packed 3D boot failure**.
Use 720p 2D. Original r6 does not support `force-2d.enabled`; no such marker or
UI-only recovery instructions are supplied with this baseline. Saved display
preferences are retained, not reset by the package. They live separately at
`/dev_hdd0/home/<user-id>/savedata/OPENMWPS3-W1444/INPUTCFG` and survive game
uninstallation. The owner reported that 3D had been enabled before the clean
reinstall that black-screened. Persisted 3D is the leading explanation; a
package regression or exact cause was not established. Back up and rename
only that preference folder to reset selection; do not edit the checksummed
record as text or remove gameplay saves.

All 7,619 raw payloads and the finalized header passed package verification;
both temporary stages were removed after rechecking all original inputs.
No executable rebuild, RPCS3 run or new physical test was performed for this
packaging. Prior accepted r6 runtime evidence retains its original scope.
The [r6-ui rejection record](../reports/input/wp1444-traversal-r6-ui-hardware-rejection.json)
records the owner's failure report without changing earlier integrity receipts.

This baseline does not declare the full port complete. Residual pop-in,
sustained whole-map traversal, target frame rates, advanced water and stereo
remain open.

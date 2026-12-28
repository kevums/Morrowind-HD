# WP1444 traversal-r6 standalone baseline

The owner explicitly confirmed **wp1444-v2.71-traversal-r6** as the best
working, authoritative baseline on 2026-09-28. Preserve this exact release
for all future work. This package contains the original r6 executable and
settings layout, retaining the earlier WP1441 UI/loading screens and excluding
the later r6-ui merge. The confirmation is recorded in
`reports/input/wp1444-r6-owner-baseline-confirmation.json`.

The finalized package and completion receipt are recorded in
[the current baseline](current-baseline.md) and
`reports/input/wp1444-traversal-r6-standalone-baseline.json`.

## Contents and identity

The full package contains all 401 unchanged original r6 runtime files, the
pinned 7,212-file local GOTY data set, and six additional original base videos.
There are 7,619 files, including Morrowind, Tribunal, Bloodmoon and all 17
original base/expansion videos. No previous base or content supplement is
required. This private package uses the owner's local game files.

The original update SHA256 is
`641e2feb731cdbce272d36ba85e9e0bc25c07a030e87bce5240d25fbd9571a5b`.
EBOOT SHA256 is
`59f4e81e6c7506b746c0fff49f7d07b5637917166323e390fa76e6ae6bbf568d`.
The native identity is
`artifacts/diagnostics/wp1444-traversal-nativepack-v19/candidate-identity.json`,
SHA256 `fc288435f4ef0b338668c82b469535c40c800b75594cb782543c7a8db4904011`.
The source/object sets are v16, with radial fog v2 and source checkpoint
`f30a3ce6`. Use that retained build provenance; root production sources remain
parked at an older checkpoint.

The original r6 and later r6-ui update manifests have identical path sets.
Only `USRDIR/EBOOT.BIN` and
`USRDIR/openmw/resources/vfs/mygui/openmw_settings_window.layout` differ.
Both are restored to original r6 bytes. This excludes the later Video menu,
deferred Exit, save-preview and stereo-recovery executable changes.
See `reports/input/wp1444-traversal-r6-ui-hardware-rejection.json` for the
owner report and the payload comparison. Earlier package integrity receipts
remain unchanged; successful packaging does not establish successful boot.

## Construction and verification

Use `tools/package_standalone_baseline_wp1444.py` with `--release r6` on
**every phase**:

1. Windows Python: `prepare` audits and stages the original release and owner data.
2. Windows Python: `export-linux` streams the stage into the isolated WSL cache.
3. Ubuntu-24.04 Python: `package` verifies all staged hashes, packs the files,
   decrypts and checks every full raw payload, and finalizes/checks the header.
4. Windows Python: `finish` rechecks original inputs and the final PKG,
   validates and removes both temporary stages, and writes completion receipts.

The output directory is `artifacts/baseline/wp1444-v2.71-traversal-r6`.
Require `passed=true` and matching hashes in its `BASELINE.json`,
`PACKAGE-VERIFICATION.json`, `STAGE-IDENTITY.json` and `SHA256SUMS` before delivery.
No executable rebuild or RPCS3/hardware run is part of this packaging.
Prior accepted r6 gameplay evidence retains its original scope.

## Installation

Install the finalized `.gnpdrm.pkg` with PS3 Package Manager, over title
`OMWP00010` if already installed. Version remains `02.71`. No gameplay saves
or saved controller/display profiles are included. Managed settings defaults
and the empty managed `openmw.cfg` match the original r6 update exactly.

Use 720p 2D. Original r6 still has the owner-reported frame-packed 3D boot
failure and does not support the later `force-2d.enabled` recovery marker.
The package retains saved display preferences; it does not reset them.
Full stereo, target frame rates, sustained whole-map traversal, remaining
pop-in and advanced water remain open work.

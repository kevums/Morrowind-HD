> **Superseded after PS3 boot failure, 2026-09-28.** The owner reports that this r6-ui package boots to black. Use the original [traversal-r6 baseline](wp1444-r6-standalone-baseline.md). The structural package checks below remain historical; they do not demonstrate a successful hardware boot.

# WP1444 traversal-r6-ui standalone baseline

The owner requested a complete baseline PKG of `wp1444-v2.71-traversal-r6-ui`.
This supersedes the earlier instruction to record r6 without creating a new
package. The selected executable is the existing UI/recovery merge; this work
does not rebuild it or make additional gameplay changes.

The output location is
`artifacts/baseline/wp1444-v2.71-traversal-r6-ui/openmw-ps3-wp1444-v2.71-traversal-r6-ui-baseline.gnpdrm.pkg`.
`BASELINE.json` beside it and
`reports/input/wp1444-traversal-r6-ui-standalone-baseline.json` are the completion
receipts. Require `passed=true` and a matching package hash before using it.

Completed and verified on 2026-09-28: **1,154,671,296 bytes**, SHA256
`a5a4451ff3b289a360d7173be60bf34b166b660c2f54b095e707967e3bb75cd8`.
All 7,619 raw payload files and the finalized header pass verification.
Both temporary stages were removed, and all original inputs remain unchanged.

## Contents and identity

- All 401 payload files from the exact r6-ui update, unchanged.
- The pinned 7,212-file local Morrowind GOTY content set: Morrowind, Tribunal
  and Bloodmoon masters/archives, loose audio, fonts, and expansion videos.
- All seven original base-game videos in the existing media path. The intro
  is already part of the update, so six additional files are added.
- The final payload contains 7,619 files, including 17 original videos.
- No gameplay saves, saved controller/display profiles, active recovery marker or
  obsolete content-supplement configuration is installed.
  Managed settings defaults and the empty managed openmw.cfg are retained
  exactly from the UI update.

The update package SHA256 is
`f6b6abf507df8dfc5f3e5c40ee8ad8c5161aed719a5e3df8113b9f689b3d7e9f`.
EBOOT SHA256 is
`4d4ef895272826dadb6365fb017c9d542dcf182a544acea721ed03eb002f2da0`.
The selected native identity is
`artifacts/diagnostics/wp1444-traversal-r6-ui-nativepack-v1/candidate-identity.json`,
SHA256 `d3c9d5fae31587ed86d57b92e7c335ef760f5063e16606131f561e77208cc9ca`.
The original r6 package and UI update remain intact.

## Construction and checks

`tools/package_standalone_baseline_wp1444.py prepare --release r6-ui` verifies the exact UI
update and native identity, audits the owner's data against the pinned GOTY
lock, copies and hashes each staged file, and checks the installed configuration
against the complete layout. Preparation can run with Windows Python to avoid
repeated cross-filesystem metadata calls. Source paths in its receipt are
relative to the workspace, so packaging can consume them in WSL.

For historical reproduction only, pass `--release r6-ui` on every phase:

1. `prepare` with Windows Python to audit and stage the local files.
2. `export-linux` with Windows Python to stream the stage into an isolated
   WSL cache directory, without retaining an extra tar archive.
3. `package` under the pinned Ubuntu-24.04 toolchain. It verifies every copied
   file again, creates the PKG with the established bytearray packager, decrypts
   and checks every complete payload against its source hash, checks file
   lengths and inventory, and finalizes/verifies the header.
4. `finish` with Windows Python to recheck original inputs and the final
   package, write installation/recovery notes, remove both owned temporary
   stages, and publish the completion receipts and checksums.

The local WSL stage avoids thousands of slow cross-filesystem metadata calls
inside the packager. Verification gates and payload bytes are unchanged.
Only this baseline's generated staging files are removed after verification;
the final package, manifests, inventory, checksums and reproduction inputs
remain. Neither original source files nor earlier installers are removed.

No game executable is rebuilt and no RPCS3 or physical hardware run is claimed
for this packaging. Prior r6 runtime observations do not qualify the changed
r6-ui executable. See [UI merge evidence](wp1444-traversal-r6-ui-merge.md).

## Installation and known limits

Install the finalized `.gnpdrm.pkg` with the PS3 Package Manager. It contains
the runtime and local game content for a fresh installation; no older base,
content supplement or update is required. Title ID remains `OMWP00010`, version
`02.71`. Installing over that title does not replace saves or saved controller/
display profiles; managed settings defaults are installed as in the UI update.

Start in 720p 2D. The owner reported frame-packed 3D preventing boot on original
r6. The UI variant adds bounded configuration, fallback and manual recovery,
but actual PS3/HDMI recovery remains unqualified. `RECOVERY-2D.txt` and the
optional empty `force-2d.enabled` file are supplied outside the payload.
The full port, target frame rates, massive-map traversal and advanced water
rendering are not declared complete by this baseline packaging.

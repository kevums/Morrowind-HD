# WP-350 native pre-game shell

Status: `native_frontend_savedata_handoff_shell_complete_openmw_boot_pending`;
evidence level: `host_tested_ps3_linked_and_rpcs3_executed`.

## Outcome

The title now has a fixed native pre-game page for DualShock 3, Move plus
Navigation Controller, and Dual Move. The page is gamepad-first, shows only
profile-applicable choices, displays the shared fail-closed readiness gate, and
pumps/restarts native Eye/GEM preview tracking for tentative Move selections.

An original direct-pixel renderer scales at 720p and 1080p without fonts or
game assets. The native pad adapter excludes the Navigation Controller from
the DS3 gate. CellSaveData stores one exact 16-byte `OMPI` record as
`OPENMWPS3-INPUT/INPUTCFG`.

Confirm is transactional: the selected configuration remains unpublished
until the exact record save succeeds. A failed write aborts only the unpublished
commit and returns the same selection to editing for retry. A successful write
locks the page and exposes the canonical gameplay configuration.

## Verification

Release and ASan/UBSan suites pass 14/14. Coverage includes dynamic page rows,
edge-triggered/wrapping navigation, every readiness state inherited from
WP-340, deterministic 720p and 1080p output, pitch-padding canaries, transient
notices, immutable successful handoff, and failed-persistence rollback/retry.

Pinned PS3 GCC 13.2.0 compiles and links the general, Move, and pre-game probes
with warnings as errors. Linked section totals are 1,653,779, 562,299, and
599,259 bytes respectively.

Pinned RPCS3 `0.0.42-19745-2dc6cf01` ran the final automated PPU binary with
`--no-gui`. The retained run loaded and saved `INPUTCFG` with exact 16-byte
transfers, presented 181 frames, produced render hash
`f80679e5cb95faab`, published profile 0, and exited normally. Guest result
SHA-256 is
`ce204bbad8ed818ef83285e104f6be010fe80b09a9b26e14d9100f4f0aa41c67`;
the saved record SHA-256 is
`f238b24c2eae28a362d9bac609603e93323adab56383daec0157e604bd4d6ec0`.

## Rolling package

The interactive hardware binary has automation disabled. Its finalized
two-file rolling update is:

`artifacts/updates/wp350-v0.55-pregame-shell/openmw-ps3-wp350-v0.55-pregame-shell-update.gnpdrm.pkg`

It is 135,792 bytes with SHA-256
`9932ef0311cb8f7d35662b20fdc820f12dc9eda01681847b1ab3d11f785c4158`.

## Evidence boundary

RPCS3 proves the PPU shell, CPU-written display buffers, menu transaction, and
savedata callback sequence. Its automation deliberately supplies DS3-ready
state, so physical pad identity, Eye/Move/Nav behavior, calibration usability,
full camera-space reach/inversion, HDMI output, and performance remain hardware
checks. The shell writes `openmw_runtime_bound=0`; no claim is made that this
checkpoint starts OpenMW or the game content.

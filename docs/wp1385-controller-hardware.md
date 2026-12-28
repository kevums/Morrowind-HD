# WP1385 controller release delivery

The full port goal remains active. WP1385 stages the WP1383 controller correction
over the WP1381 menu-first payload and validates ordinary New Game on that exact
hardware payload. ROOT remains the old WP1350 baseline; never build it directly.
No native compilation occurred in this work package.

The executable is unchanged from WP1383/WP1384:
`bcef0579241882a91bb57317664b1297e0e1bf082c1fdb74e691fedf744e378a`.
It contains one rebuilt controller object and 42 retained selected game objects.
WP1384's matched control/candidate observation establishes the menu-release
correction for the tested horizontal look-axis path. WP1385 does not extend that
claim to all axes, modal paths, disconnection, Move, stereo or hardware timing.

The 398-file stage at `artifacts/diagnostics/wp1385-controller-hardware-v1`
differs from WP1381 only in EBOOT, PARAM.SFO and the renamed passive label.
Configuration and settings remain byte-identical. Version is 02.47, title ID
OMWP00010; fresh profile/startup use W1383, private capture suffix `.w1383of`.
The private capture key, game content and save fixtures are excluded from the
hardware payload. New Game w1375, GPU w1374 and RSX wait w1372 traces are retained.
Manifest SHA-256:
`5300e5b7a7237c64ebf03f858d878209e5bb4dfa90e2976f2f76c206327ba0da`.

## Ordinary New Game

`reports/runtime/wp1385-new-game-rpcs3-0001` is CLOSED after 915.735 seconds.
All 398 payload and six owner-file audits and restoration checks pass. No guest
logs or memory were read while live. Zero fatal/ENOMEM lines and no stalled RSX
wait phase. Forty durable New Game checkpoints exactly match stdout; dispatch
took 254.257681 seconds under static interpretation, not a hardware timing.

Eight observed external controller commands select New Game, enter name `1`,
accept the keyboard, attempt name confirmation, retry it, dismiss the tutorial,
request a frame and finish. The 250ms name-confirm press left the dialog open;
the observed 1200ms retry dismissed it. The subsequent tutorial was observed and
dismissed with another 1200ms press. Fourteen owned-window images record the
sequence. Native 1280x720 pixels pass size/FNV/lossless conversion checks; manual
inspection shows the ship, Jiub, guard and crosshair after tutorial dismissal.

The original frozen runner returns failure: 49 of 50 checks pass, with only
`controller_helper_completed` false because it expected exactly seven commands.
Its original result, runner, assessor and pre-run inputs remain unmodified.
The generic session gate also remains false. A separately derived offline
assessor requires this exact sole failure, checks all eight command/receipt
hashes, order, buttons, durations and helper completion, and retains the original
failure in its review. Packaging explicitly requires that reviewed retry path.
This is not recorded as a pass from the original runner.

## Reproducibility

- `wp1385-new-game-inputs-v1.json` freezes 24 inputs before launch.
- `wp1385-new-game-tool-derivation.json` and `wp1385-package-tool-derivation.json`
  describe the six original generated tools; `wp1385-delivery-tool-reconstruction-v1.json`
  reconstructs them and rehashes both 398-file stages.
- `wp1385-retry-tool-derivation-v1.json` reconstructs three separate offline retry
  review/package tools without changing their original counterparts.
- `wp1385-new-game-review-v1.json` audits the closed run and records the failed
  original check alongside the successful helper completion recheck.
- `wp1385-new-game-visual-v1.json` seals the inspected native frame, 14 host
  images, original reconstruction and retry-tool derivation.
- `wp1385-hardware-package.json` independently audits the signed package and
  runtime evidence. All reports above are under `reports/input`.

Staging first failed before writing its output because a Windows relative path
needed normalization for WSL. The corrected stage passed. An initial derivation
count guard found 14 occurrences rather than 16 and was corrected before output
generation. Neither failure changed the product image. Signing's WSL NAT fallback
warning is retained in the package log.

The intro movie is absent from the emulator fixture, and tutorial text retains
mouse-look wording. Complete release/save/reload, map/menu correctness, physical
New Game/stereo freezes and the full performance/Move/content goals remain open.
No additional distant-land workload was enabled. Hardware instructions are in
`docs/wp1385-hardware-check.md`.

Signing and independent audit pass: 398 files, 63 directories, 461 items,
APP_VER/VERSION 02.47, title OMWP00010. Final GNPDRM package is 26,618,880 bytes,
SHA-256 `314c40f997e459d0ceda49128dfe0a51288d395862a63c92440b39d2f7086e02`.
`wp1385-delivery-seal-v1.json` rehashes package, visual and runtime evidence,
reconstructs the three retry tools and verifies all 24 pre-run inputs unchanged.
The package log is `reports/input/wp1385-hardware-package-v1.log`.

All sessions are terminal: staging 71886/69559 (runners 38308/8284), runtime
85445 (runner 15348, RPCS3 32176), signing/audit 50773 (runner 10172). The helper
exited; no RPCS3 remains. Independent ReadWrite/FileShare.Read shared-lock probe
passed and MAG was notified. Unrelated WP1182 changes and old scratch remain.

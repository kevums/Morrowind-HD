# WP-535 physical PS3 runtime-entry check

This procedure checks the exact v0.76 game shell whose early runtime ordering
reaches the native pre-game loop on two RPCS3 versions. It supersedes the
v0.74 procedure; the older artifact initializes C++ globals before the pinned
PSL1GHT and Newlib runtime is ready.

## Artifact identity

Use:

`artifacts/updates/wp535-v0.76-early-runtime-locks/openmw-ps3-wp535-v0.76-early-runtime-locks-update.gnpdrm.pkg`

- package bytes: `18,337,264`
- package SHA-256:
  `c7578eddfddff3e503fda2e3bb66f8fac2f52c99a6a7b0141bdd9cbc5bb9007f`
- packaged EBOOT bytes: `18,335,648`
- packaged EBOOT SHA-256:
  `de783fa3ba9f76b73254487ce1705e2ec29c5515553911065e20fad5f42a5186`

Do not substitute v0.74, v0.75, an earlier package, or a standalone probe.

## Before launch

1. Record the PS3 model, firmware/HEN or CFW version, output mode, and attached
   DualShock 3, Navigation Controller, Move controllers, and PlayStation Eye.
2. Through the same trusted file manager or FTP workflow normally used on the
   console, remove only these stale diagnostic files if present:

   - `/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`

3. Install the exact package and launch it normally. Do not install Bethesda
   or mod data for this startup-only check.

## Observe

- If the native pre-game screen appears, photograph it if practical, exercise
  it with the DualShock 3, keep the profile on DualShock 3, and commit the
  selection.
- Record the first visible screen, any return to XMB, freeze, shutdown, system
  error, and elapsed time.
- Allow at least two minutes after committing the selection. If no screen is
  visible, allow two minutes from launch before terminating.
- Retrieve all diagnostic files before launching the package again.

Interpret the greatest contiguous sequence in
`/dev_hdd0/tmp/openmw_ps3_wp530_startup_trace.txt` as follows:

| Sequence | Meaning |
| ---: | --- |
| 1 | OpenMW `main` entered |
| 2 | `GameShell::begin` entered |
| 3 | native pre-game loop entered |
| 4 | native pre-game loop returned |
| 5 | saved pre-game profile validated |
| 6 | renderer handoff began |

Sequences 1 through 3 with no sequence 4 mean the application is still inside
the interactive pre-game path. The production pass remains
`/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt` containing exactly:

```text
OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1
```

A trace or visible screen localizes startup, but only that unchanged marker
proves completion of the current game-shell bootstrap.

## Return evidence

Return the model/firmware/controller notes, elapsed behavior, a photo or video
if practical, and every retrieved diagnostic file. This does not prove content
loading, Morrowind/Tribunal/Bloodmoon playability, Move tracking, frame-packed
stereo, or performance.

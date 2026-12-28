# WP-530 physical PS3 ordered startup-stage check

This procedure determines how far the exact v0.74 diagnostic game shell starts
on a retail PS3 capable of running PSL1GHT homebrew. It supersedes the v0.73
entry-only procedure because it can distinguish OpenMW `main` from the
interactive native pre-game loop and the later renderer handoff.

## Artifact identity

Use:

`artifacts/updates/wp530-v0.74-startup-stage-trace/openmw-ps3-wp530-v0.74-startup-stage-trace-update.gnpdrm.pkg`

- package bytes: `18,337,264`
- package SHA-256:
  `dc1b574bdcf5f7665e719217b4c67b6edda9225f9ce217638936987a95ca6799`
- packaged EBOOT bytes: `18,335,648`
- packaged EBOOT SHA-256:
  `a29b5f519c171d4b5bc57b3bac6d77adeb5805b4a0733b553e3f8abf8503802f`

Do not substitute v0.73, an earlier package, or a standalone probe.

## Before launch

1. Record the PS3 model, firmware/HEN or CFW version, output mode, and whether
   a DualShock 3, Navigation Controller, Move, and PlayStation Eye are
   connected.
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
- Allow at least two minutes after committing the pre-game selection. If no
  screen is visible, allow two minutes from launch before terminating.
- Retrieve all diagnostic files before launching the package again.

The ordered trace file contains zero or more lines of this form:

```text
OPENMW_PS3_STARTUP_STAGE schema=1 sequence=1
```

Interpret the greatest contiguous sequence as follows:

| Sequence | Meaning |
| ---: | --- |
| 1 | OpenMW `main` entered |
| 2 | `GameShell::begin` entered |
| 3 | native pre-game loop entered |
| 4 | native pre-game loop returned |
| 5 | saved pre-game profile validated |
| 6 | renderer handoff began |

Sequences 1 through 3 with no sequence 4 mean the application entered and was
still inside the interactive pre-game path. The separate production pass
artifact remains `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt` containing exactly:

```text
OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1
```

A trace line or visible screen is useful ordered evidence, but only the final
marker proves completion of the current game-shell bootstrap. Files left from
an earlier launch are invalid, which is why stale-file removal is mandatory.

## Return evidence

Return the model/firmware/controller notes, elapsed behavior, a photo or video
if practical, and every retrieved diagnostic file. This check localizes
bootstrap entry only. It does not prove content loading, Morrowind/Tribunal/
Bloodmoon playability, Move tracking, frame-packed stereo, or performance.

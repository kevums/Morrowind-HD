# WP-520 physical PS3 game-shell entry check

This procedure answers one question that RPCS3 0.0.30 cannot: does the exact
v0.71 production SELF enter the native OpenMW game-shell bootstrap on a retail
PS3 capable of running PSL1GHT homebrew?

## Artifact identity

Use:

`artifacts/updates/wp510-v0.71-continuous-arcdash/openmw-ps3-wp510-v0.71-continuous-arcdash-update.gnpdrm.pkg`

- package bytes: `20,037,680`
- package SHA-256:
  `fda7095df5b4834785fb0cdc54ee509cc9b33b270b0e5b34946f1572056febcb`
- packaged EBOOT SHA-256:
  `21e4dac522990eb6138c26dfb16552e332bfcff364cded9d0a0c564cb9030821`

Do not substitute an earlier package or a standalone probe.

## Before launch

1. Record the PS3 model, firmware/HEN or CFW version, output mode, and whether
   a DualShock 3, Navigation Controller, Move, and PlayStation Eye are
   connected.
2. Through the same trusted file manager or FTP workflow normally used on the
   console, remove only these stale diagnostic files if present:

   - `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp475_rsx_sink.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp480_frame_lifecycle.txt`
   - `/dev_hdd0/tmp/openmw_ps3_wp495_pregame_handoff.txt`

3. Install the exact package and launch it normally. Do not install Bethesda
   or mod data for this entry-only check.

## Observe

- If the native pre-game screen appears, exercise it with the DualShock 3,
  leave the profile on DualShock 3, and commit the selection.
- Record the first visible screen, any return to XMB, freeze, shutdown, or
  system error, and elapsed time.
- Allow at least two minutes after committing the pre-game selection. If no
  screen is visible, allow two minutes from launch before terminating.
- Retrieve any of the four diagnostic files listed above before launching the
  package again.

The primary pass artifact is
`/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt` containing exactly:

```text
OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1
```

The pre-game, RSX-sink, and frame-lifecycle files are useful ordered secondary
evidence. A file from before this launch is invalid, which is why the stale-file
removal step is mandatory.

## Return evidence

Return the model/firmware/controller notes, elapsed behavior, a photo or video
of the visible result if practical, and the retrieved diagnostic files. This
check proves bootstrap entry only. It does not prove content loading,
Morrowind/Tribunal/Bloodmoon playability, Move tracking, frame-packed stereo,
or performance.

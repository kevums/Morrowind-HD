# WP-525 physical PS3 compact game-shell entry check

This procedure answers the question that RPCS3 still cannot: does the exact
v0.73 compact production SELF enter the native OpenMW game-shell bootstrap on
a retail PS3 capable of running PSL1GHT homebrew?

## Artifact identity

Use:

`artifacts/updates/wp525-v0.73-compact-inline-game-shell/openmw-ps3-wp525-v0.73-compact-inline-game-shell-update.gnpdrm.pkg`

- package bytes: `18,337,136`
- package SHA-256:
  `dd0e2a77cb26873cbee98f6c22ddc12ed5a85cda630a1ac604ff75a604656a44`
- packaged EBOOT bytes: `18,335,536`
- packaged EBOOT SHA-256:
  `d83c4e0e4c79e6bca619fbf4d67a314da9e70aeeaf0d6454dc1fe03a362f98df`

Do not substitute v0.72, an earlier package, or a standalone probe.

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

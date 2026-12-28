# WP-500 native OpenMW gameplay input consumer certificate

Status: the production OpenMW input manager now consumes the immutable
pre-game binding; DS3 retains SDL ownership; Move input is authoritative and
fails neutral; the complete shell links, packages, and reaches RPCS3's known
pre-main loader boundary

## Player-reference transaction

Move confirmation now requires the player to hold the primary Move at the
configured shoulder and point it forward. The runtime derives the
camera-to-player rotation and camera origin from that pose. It publishes this
calibration with the selected `InputConfiguration`; a Move publication without
valid calibration fails closed and never substitutes DS3.

The persisted `INPUTCFG` record remains exactly 16 bytes. Calibration is
process-local and deliberately recaptured each boot, so a camera relocation
cannot reuse stale spatial data. DS3 needs no calibration. The probe's
`player_space_calibrated=1` means its reference gate was satisfied; its
selected DS3 profile did not execute a physical Move reference pose.

## Production gameplay consumer

`MWInput::InputManager` starts `Ps3OpenMwInputRuntime` from the immutable
binding. For DS3 the adapter leaves OpenMW's normal SDL channels untouched.
For either Move profile it restarts Eye/GEM tracking, converts camera poses to
player space, derives controller pointing axes, runs the common motion router,
and supplies authoritative `[0, 1]` values to `BindingsManager` for menu,
activate, use, jump, sneak, movement, and look.

OpenMW mechanics and Lua input readers therefore see the same action channels
they already consume. A missing frame preserves the prior sample; tracking,
transform, or routing failure and disabled controls publish neutral Move
values. Smooth look uses centered action axes. Snap look directly yaws the
player only when looking is enabled and no GUI is active.

Startup fails if the binding, runtime, or marker cannot initialize. The
production marker is `/dev_hdd0/tmp/openmw_ps3_wp500_input_consumer.txt`, and
TTY telemetry identifies startup plus the first ready or failed sample.

## Host and Cell gates

All 20 configured host tests pass, including the new OpenMW adapter test. They
cover held/edge actions, reference-pose math, aim axes, the Move publication
gate, channel authority, neutral failures, snap turn, and ArcDash sideband.
All 99 renderer/evidence tests pass.

The complete 390-step OpenMW rebuild succeeds under GCC 13.2.0 PPU in
`gnu++20` mode. It compiles the production `MWInput` edits and links these
symbols:

- `MWInput::InputManager::updatePs3GameplayInput(bool)`
- `OpenMWPS3::Input::OpenMwInputAdapter::update(...)`
- `OpenMWPS3::Input::Ps3OpenMwInputRuntime::start(...)`
- `OpenMWPS3::Input::Ps3OpenMwInputRuntime::update()`

The shared pre-game debug ELF is 2,619,936 bytes with SHA-256
`df78307352f1ba50047411ad4ed54867b4aa7d31b7bf7c0c52174a8dfcb2816e`.
The complete debug ELF is 1,081,309,272 bytes with SHA-256
`1042f8dc760064b392ed5ba4279f0c69df7991fd1cd0825a31550209da55d08d`.
The 15,999-byte additive upstream patch has SHA-256
`11a70b96e7b1119deff1c033dd828fffd677706cf5e37faa2a88e384d26e40d7`
and passes an exact reverse-apply check against the built source.

## Exact RPCS3 probe

Pinned RPCS3 `0.0.42-19745-2dc6cf01` executes the exact v0.68 probe EBOOT and
exits zero. It loads and saves 16 bytes, presents 61 frames, retains render
hash `f80679e5cb95faab`, reports no guest failures, publishes binding generation
one, and records the satisfied reference gate. Evidence is retained under
`reports/runtime/wp500-pregame-reference-rpcs3-certified`.

## Rolling updates

Both payloads contain exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| v0.68 probe EBOOT | 136,336 | `26ac1ef17db1e58e5315add2d3ffd7ad17e14b930686d3b31310493f95e64068` |
| v0.68 finalized package | 137,968 | `a192c5808a9a0227e29aa36fe8ec981622e0b825c194922c88c1d5355a16cf4d` |
| v0.69 stripped/sprxlinked ELF | 61,284,712 | `fe80f8b70faf2b9de98dfee4bcf90f7ba3db3fe84711b039e4b13f1d6e2b7991` |
| v0.69 game-shell EBOOT | 20,027,024 | `25cc457b3f061abf06ec031d7c18b35db2e233c7705f2f667f7515142d74fe5b` |
| v0.69 finalized package | 20,028,656 | `5820bf5dd4aa2c5308c3727c5d45dc1c9fc4ae85e6e1d7961f882b8badce469d` |

## Complete-shell RPCS3 boundary

RPCS3 accepts the exact v0.69 SELF, reads its OPD at 2.573 seconds, reaches
`cellProcessElf` at 489.989 seconds, and reaches `_sysProcessElf` at 490.052
seconds. The bounded runner completes evidence capture at 601.226 seconds with
zero fatal lines and unchanged configuration SHA-256
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`.
Evidence is retained under
`reports/runtime/wp500-gameplay-input-consumer-rpcs3-cold-final`.

The boundary occurs before OpenMW `main`, so RPCS3 cannot emit the production
input marker. WP-500 proves the compiled and linked consumer, portable action
behavior, shared pre-game transaction, exact rolling packages, and complete
SELF acceptance. It does not claim physical Move reference capture,
controller usability, tracked-hand rendering, downstream motion combat or
ArcDash collision integration, simultaneous Move/frame-packed performance, or
physical-console execution.

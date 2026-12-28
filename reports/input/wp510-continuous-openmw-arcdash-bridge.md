# WP-510 continuous OpenMW ArcDash bridge certificate

WP-510 is accepted at the production-link, host-test, package, and emulator
loader boundary. The complete OpenMW 0.51.0 PPU target links dual-Move ArcDash
to the real Bullet player shape, complete-only bounded Detour paths, OpenMW's
ordinary queued movement, and a continuously refreshed dotted preview.

## Integrated behavior

- A ready, generation-matched `DualMove` sideband drives aim and commit.
  Stale input, menus, disabled controls, player incapacitation, or a worldspace
  change cancels traversal.
- Bullet ray queries, player-shape clearance, and player-shape sweeps validate
  the target and every traversal frame. Detour uses fixed 32-entry polygon and
  straight-path buffers with walk/swim flags and accepts only a path that
  reaches both the destination polygon and `DT_STRAIGHTPATH_END`.
- The bridge runs after mechanics and before physics. It rotates requested
  world velocity into player-local OpenMW units and calls only
  `World::queueMovement`; dry-land vertical requests are zeroed so the normal
  actor solver owns terrain, steps, gravity, and contacts.
- Debug-drawer cubes form the dotted aim arc and valid landing marker. Runtime
  telemetry carries controller request, successful queueing, next-frame
  observed movement, Detour/path, collision, visibility, and constant-zero
  blackout/instant/absolute/fade evidence.

## Gates

| Gate | Result |
| --- | --- |
| Current WSL host CTest | 17/17 passed |
| Prior full configured host CTest | 20/20 passed |
| WP-510 evidence suite | 105/105 passed |
| GCC 13.2 PPU changed sources | compiled |
| Complete OpenMW PPU target | linked |
| Integration and zlib overlay reverse-apply | passed |
| v0.71 payload | exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN` |
| Exact v0.71 SELF in RPCS3 static interpreter | accepted; `_sysProcessElf` boundary observed |

The complete debug ELF is 1,082,355,424 bytes with SHA-256
`522d931582740a31851b3752e947ad70d5793726a844774e54a6ccb426e7fa61`.
Its loadable text is 58,919,935 bytes, 136 bytes below the v0.70 comparison.
The v0.71 EBOOT is 20,036,048 bytes with SHA-256
`21e4dac522990eb6138c26dfb16552e332bfcff364cded9d0a0c564cb9030821`.
The finalized package is 20,037,680 bytes with SHA-256
`fda7095df5b4834785fb0cdc54ee509cc9b33b270b0e5b34946f1572056febcb`.

RPCS3 0.0.30-16148 read the OPD at 1.640895 seconds and logged
`_sysProcessElf` at 11.711449 seconds under the isolated static PPU
interpreter. Final capture reported zero fatal lines, no timeout
classification, and an unchanged global configuration. The exact same SELF
still exhausts RPCS3's fixed LLVM JIT region during full precompilation at
887.389 seconds; that diagnostic is retained separately and is not presented
as live ArcDash execution.

## Remaining physical boundary

OpenMW `main` and live ArcDash were not observed in RPCS3. Physical PS3 testing
is still required for dual-Move aim/commit, real Bullet/Detour traversal,
preview quality, collision feel, controller usability, and dual-Move plus
frame-packed 30 FPS.

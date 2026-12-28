# WP-505 native Move interaction bridge certificate

WP-505 is accepted at the production-link and packaged-emulator boundary. The
complete OpenMW 0.51.0 PPU target links tracked first-person hand presentation,
motion attack type and charge, and Move-held blocking into ordinary OpenMW
rendering and mechanics. ArcDash remains explicitly outside this package.

## Integrated behavior

- `GameplaySidebandBinding` publishes each complete routed frame with its
  configuration generation and a nonzero sequence. Clearing replaces all
  sideband values, preventing stale hand, attack, or block state.
- `OpenMwHandPresentationTransform` validates optical player-space poses,
  converts metres and axes to OpenMW scene units, and applies handed mesh
  alignment. After update traversal, the first-person player animation applies
  valid targets to the forearm bones and refreshes skeleton matrices.
- Classified Chop, Slash, or Thrust selects OpenMW's normal player attack
  animation. Motion charge feeds normal wind-up calculation; no direct damage
  path was introduced. Move blocking additionally requires `blockHeld`, while
  DS3 behavior is unchanged.

## Gates

| Gate | Result |
| --- | --- |
| Host CTest | 20/20 passed |
| WP-505 evidence suite | 104/104 passed |
| GCC 13.2 PPU changed sources | compiled |
| Complete OpenMW PPU target | linked |
| Overlay forward/reverse apply | passed |
| v0.70 payload | exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN` |
| Exact v0.70 SELF in RPCS3 | accepted; `_sysProcessElf` boundary observed |

The complete debug ELF is 1,081,482,944 bytes with SHA-256
`c6934d54e6dd6247b1539e0d038b2eee1b4a90e75dd8d4ed720e12a72a59201f`.
The v0.70 EBOOT is 20,035,248 bytes with SHA-256
`c5e722e0920361c95ad9e846e42fa9603860016fdbcc3e0317d39606586aaba8`.
The finalized package is 20,036,848 bytes with SHA-256
`0403f79f7d916a9873b59a5cb3ae6771de1d00ca55febb8f9a713071d68f8e69`.

RPCS3 0.0.42-19745 read the OPD at 2.665479 seconds and logged the
repeatable `_sysProcessElf` pre-main limitation at 655.233094 seconds. The
bounded run completed evidence capture at 701.205 seconds with zero fatal
lines, no timeout classification, and an unchanged configuration. Because
OpenMW `main` was not observed, this does not claim that hands were rendered or
combat was exercised in-game.

## Remaining physical boundary

Physical PS3 testing is still required to tune hand alignment and validate
Move combat feel, controller usability, and dual-Move plus frame-packed 30 FPS.
ArcDash still requires a Bullet/Detour collision and navigation adapter.

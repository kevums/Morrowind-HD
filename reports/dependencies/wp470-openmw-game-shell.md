# WP-470 Cell OpenMW game-shell certificate

Status: the complete selected OpenMW 0.51.0 game target compiles, links,
strips, encrypts, and packages for Cell; exact final-SELF entry remains blocked
before `main` by an RPCS3 loader limitation

## Linked game target

The cumulative OpenMW 0.51.0 source at commit
`f4bec41444214a7903bebd178389ca22ca13f646` now produces a real PowerPC64,
big-endian executable with entry point `0x10000000`. The debug-rich link is
1,079,515,576 bytes with SHA-256
`c1d1bc7a032fd5415fb4820fb46ecca0e6b61311d6052c5d1e7178af4111a92d`.
It contains the 369-member `openmw-lib`, the complete 437-member components
archive, and the executable entrypoint/compatibility sources.

The final link required Cell-wide `-mminimal-toc` policy for OpenMW,
components, OpenAL Soft, ICU C++, and FFmpeg C objects; GNU static archive
rescans for SQLite/VFS; an explicit FFmpeg order; no separate `libdl`; the
PSL1GHT `sysfs` surface; bounded newlib filesystem shims; and flat OpenAL
forwarding headers. The dependency scripts now encode those policies instead
of relying on the one-off rebuilds that discovered them.

## Fail-closed bootstrap

The PS3 `main` calls `GameShellBootstrap` before OpenMW logging or configuration.
It resets the legacy GL compatibility boundary, emits
`OPENMW_PS3_GAME_SHELL_BEGIN schema=1 boundary_reset=1`, and writes the same
proof to `/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`. A native RSX command sink
is not installed yet. State/query calls are bounded, while unlowered draws,
texture uploads/copies, and readback fail closed with `GL_INVALID_OPERATION`
and a diagnostic.

## Rolling update

The `wp470-v0.57-openmw-game-shell` install payload contains exactly
`PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| stripped/sprxlinked ELF | 60,956,920 | `d4b48e3e7e79d4cd70dca9f308ef42c428ba807cceabf58503b418db23165fd9` |
| `PARAM.SFO` | 1,040 | `ec989ed5fe088229d8943c535b20efc2a686801ba55b5266d8f1ed90a36d4515` |
| `EBOOT.BIN` | 19,915,136 | `54f9daaf629f0ee0060717e6f9bdd7a0e732e1e250de900ac0927cf7045e2836` |
| raw update package | 19,916,784 | `989293ee18d2c6e6db971928f50687f92c33da14e1728344d8ab62aa4e781d9c` |
| finalized update package | 19,916,784 | `55d15550b296204fd0a7d27cc06088b697deca7311eb8daac4afa12c0e5c45e0` |

## RPCS3 boundary

RPCS3 `0.0.42-19745-2dc6cf01` accepts the exact final SELF, reads its OPD, and
enters/leaves `ppu_initialize`. The 61-second exact-SELF run has no fatal line,
but it does not reach the guest marker.

A preceding 20-minute cold run and 10-minute warm run of the same linked target
(before adding only the filesystem marker) isolate why. The warm run traverses
the large static module surface in 23.156 seconds, then stops at:

```text
sys_prx TODO: _sys_prx_register_module(name="_sysProcessElf", ...)
```

It makes no later guest syscall and emits no fatal error. The cold run reaches
the same boundary and remains there. RPCS3's configuration SHA-256 stays
`7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`
before and after every run. This is classified as an emulator loader limitation
before OpenMW `main`, not a physical-PS3 failure.

## Reproduction and next gate

Use `scripts/probe-openmw-game-shell-wp470.sh` with the cumulative pinned
prefixes to reproduce the link. Use
`scripts/package-openmw-game-shell-wp470.sh` to produce the rolling update and
`scripts/run-game-shell-rpcs3-wp470.ps1` to collect isolated emulator evidence.

Real hardware can disambiguate the RPCS3 TODO: delete
`/dev_hdd0/tmp/openmw_ps3_wp470_entry.txt`, launch the package, wait 60 seconds,
then check whether the marker file was recreated. That check is now useful but
does not block continued implementation of the native RSX command sink.

This certificate does not claim OpenMW `main` entry, a live MyGUI frame,
game-data loading, menu/gameplay correctness, final memory fit, target frame
rates, frame-packed stereo, Move tracking, CECHA/B offload, or physical-console
execution.

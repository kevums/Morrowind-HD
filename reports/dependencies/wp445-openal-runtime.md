# WP-445 pinned Cell OpenAL Soft runtime certificate

Status: exact host and native PPU/RPCS3 OpenAL contracts passed; real OpenMW
Cell configure accepts OpenAL and pinned zlib, then stops at Lua; full engine
audio integration and physical-console output remain open

## Pinned source and license

OpenAL Soft is pinned to version 1.23.1, tag commit
`d3875f333fb6abe2f39d82caca329414871ae53b`. The 840,185-byte archive from
`https://github.com/kcat/openal-soft/archive/refs/tags/1.23.1.tar.gz` has
SHA-256
`dfddf3a1f61059853c625b7bb03de8433b455f2f79f89548cbcbd5edca3d4a4a`.
The 23,330-byte `COPYING` has SHA-256
`d808ce217e5b611854da622b57ec29fe545584c48bc5352fae72a4b6e5074a15`.
The license is LGPL-2.0-or-later. No archive, upstream source, or built OpenAL
library is stored in the repository.

The tracked overlay is also LGPL-2.0-or-later. Static release distribution
must retain the license/notices and provide the source or relinkability
required by the exact LGPL compliance path selected for the release.

## OpenMW call surface and backend choice

OpenMW directly uses ordinary OpenAL 1.1 device/context, listener, source,
buffer, queue, pause/rewind/stop, and error APIs. It also uses EFX effects,
filters and auxiliary slots plus these optional surfaces:

- `AL_SOFT_events` and `AL_SOFT_source_spatialize`;
- `ALC_EXT_EFX` and `ALC_SOFT_HRTF`;
- `ALC_SOFT_pause_device` and `ALC_SOFT_reopen_device`;
- indexed device enumeration through `alcGetStringiSOFT`.

OpenAL Soft 1.23.1 provides that surface while retaining a C++14 baseline and
avoiding the newer revision's additional formatting dependency. The static
build retains EFX and HRTF logic but excludes utilities, examples, EAX,
dynamic loading, embedded HRTF datasets, CPU-specific SIMD, and all ordinary
host output backends.

The installed SDL2 2.31.0 PS3 port was evaluated and rejected as an output
backend. Its PSL1GHT `PlayDevice` implementation and registration are
commented out. A corresponding RPCS3 prototype stopped after
`PSL1GHT_AUD_Init` and never produced a guest result.

## Native PS3 System Audio backend

The accepted backend maps OpenAL Soft to PSL1GHT `libaudio`:

| Property | Contract value |
|---|---:|
| Output rate | 48,000 Hz |
| Output channels | 2, interleaved |
| Sample type | 32-bit float |
| OpenAL mixer update | 256 frames |
| Native ring | 8 blocks |
| Ring duration | about 42.7 ms |
| Scheduling | native audio notify event queue |
| Capture | not supported |

The port is opened and validated before use, every ring block is zeroed, and
the mixer thread renders one block for each notification. Stop joins that
thread before the queue is detached and the port/audio subsystem are closed.
The null backend remains available solely for host contracts. The Cell probe
opens the backend by the exact name `PS3 System Audio`, preventing null output
from certifying a target run.

OpenAL Soft's PSL1GHT build also needs a local compatibility header for
`std::cbrt`, `std::copysign`, `std::log2`, `std::rint`, and `std::round`.
Pinned newlib provides the functions, but the Cell libstdc++ configuration
does not expose those overloads in namespace `std`. No generic OpenAL source
call site is changed.

## Runtime contract

The contract validates a static build, named device and context creation,
OpenAL Soft identity, exact 48 kHz negotiation, every required extension and
entry point, two non-zero mono16 buffers, metadata reads, an EFX reverb,
low-pass filter, auxiliary slot/send, a positioned/spatialized source,
buffer queue depth, play, and processed-buffer progress. The result is
exported through `/dev_hdd0/tmp/openmw_ps3_wp445_openal.txt`.

| Check | Host null backend | Cell native backend in RPCS3 |
|---|---:|---:|
| Static policy | pass | pass |
| Device/context | pass | pass |
| 48 kHz frequency | pass | pass |
| Required AL/ALC extensions | pass | pass |
| Buffer create/upload/query | pass | pass |
| EFX effect/filter/slot/send | pass | pass |
| Queue depth | pass | pass |
| Playback progress | pass | pass |
| Semantic hash | `59262aa9933fbefc` | `59262aa9933fbefc` |

Startup diagnostic levels zero through four are separately built and proven
to return `passed=0`; only level five can issue the certificate.

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libopenal.a` | 1,941,242 | `9589d97594b40f8f38f5a34945929141ba33a6ca7b79748e3ec6eb86bc5233ae` |
| Cell `libopenal.a` | 2,395,714 | `2c0fbe52e0023bf1d6cbe09e5508740a23b6a6879e158d3c22764a19cfc1241b` |
| Generated libstdc++ compatibility object | 28,488 | `63ed5c5d98b14b82dcaa1bb5b3cded07bfb93a890a18e8774cbb20890987e536` |
| Host contract | 1,005,960 | `ac60188bdf3a64203fe4e3f4f0cd480abed21fd6e26fef36420c9a370bb27296` |
| Unstripped PPU contract | 12,069,216 | `a760ff38bfbafbb32a3638ca7356f8def046ce54f41944c82b24db4633296a30` |
| Packaged linked ELF | 1,907,960 | `afb528c6d84a8695c3e40766c3f749d150e8f3c5c63b2a971249282c9dcd7750` |
| EBOOT (accepted current SELF pack) | 756,928 | `d3f9941e6fb5016b0384da51c7b48d0ea3579d097737fafb0e3b8100c9ba2c86` |

`ppu-size` reports 1,819,975 text, 59,596 data, and 782,520 BSS bytes,
2,662,091 total. The gates are BSS below 1 MiB and total below 4 MiB. Archive
and executable hashes are observations, not path-independent reproducibility
claims; PSL1GHT SELF encryption is randomized.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` accepts the exact OpenAL Soft
headers and native Cell static archive. The following `find_package(ZLIB)`
also accepts pinned portlibs zlib 1.2.11. Configure stops only because Lua
headers and a Cell runtime have not been supplied.

The accepted 5,420-byte configure log has SHA-256
`641bc4982a4aaa7982f9c12ae995c0176ac532d261ff0f0ba5710236e71b5de1`.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the clean EBOOT in four isolated runs
with a 60-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, all six stages, all semantic
fields set to one, 48,000 Hz, and hash `59262aa9933fbefc`. Passing ignored
evidence directories are `reports/runtime/wp445-final-rpcs3-1` through `-4`.

The accepted fourth-run `result.txt` is 341 bytes / SHA-256
`9448fb3a5126acfc1ae943119ce2f74132d1a3b97f43d08f32e8278e2f7f1d90`.
The 202-byte guest result has SHA-256
`1364ac217b540b67fc4f027dcd5691def0b4b6796f56247b61cc534bf9b6977d`.

The complete host suite passes 16/16 in Release and 16/16 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset-audit test, and this
OpenAL contract.

Reproduce with `scripts/test-openal-wp445.sh`, prove the real OpenMW boundary
with `scripts/probe-openmw-openal-wp445.sh`, package with
`scripts/package-openal-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind openal`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: full engine audio integration, audible hardware output, underrun or
latency behavior under game load, surround routing, full OpenMW link, final
engine memory, physical-console timing, 720p/60, 1080p/30, Move/camera
behavior, or frame-packed stereo performance.

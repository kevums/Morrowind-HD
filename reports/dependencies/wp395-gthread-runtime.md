# WP-395 Cell gthread/libstdc++ supplement certificate

Status: host and PPU/RPCS3 C++ threading semantics passed; ICU may resume;
production engine-thread gate remains open

The installed Cell GCC 13.2.0 libstdc++ uses the single thread model. WP-395
therefore builds a private supplement from six exact GCC sources at peeled
revision c891d8dc23e1a46ad9f3e757d09e57b500d40044:

| Source | Bytes | SHA-256 |
|---|---:|---|
| thread.cc | 7,478 | 1b90f9ede4532632eac2b85bfab07976cf57d252a216bdfb38a0a712a6d3cc63 |
| mutex.cc | 3,033 | 8d613764b3a606ec3348b40c58a96dac4ed750a0f915a68788971b9b934cd375 |
| condition_variable.cc | 3,199 | f765fe56ab6f38c88522db76cdca3a8286e0a0fca9e88e4cd212ec45a6365c2b |
| future.cc | 3,664 | eaddadd67a51fe57f34d46b2f28c5e3f06b4b4cba4e6cb60d86edfa6b51c9eb4 |
| compatibility-thread-c++0x.cc | 4,404 | 28d7be94d7e7715c5eedb304c70467e8ecb80a4e0452ade001a3663759235bed |
| atexit_thread.cc | 5,092 | 08d493a4315b89891e1fad3e9b7df4bd6378cfb7fb3f8c9350efad5c617de393 |

These GCC runtime sources are licensed under GPLv3 with the GCC Runtime Library
Exception 3.1. The PTE substrate remains pinned to LGPL-2.0-or-later commit
cf4111050d03b5a580832c58ca98adbee508a07e and the exact 584,642-byte WP-390
archive.

The target adapter platform/ps3/toolchain/bits/gthr-default.h has SHA-256
e8701080f31edef227e8df4884ef09108643a0d9af0087cb6cf19dbb12fb3786.
It converts PTE's struct thread identity into a stable libstdc++ handle and maps
the required thread, lock, condition, once, TLS, and yield calls. The C++11
compile-only ICU surface has SHA-256
86fad0a82e7c2bd8b387041764e95ec9c438b22b2af9fbb1505f336d9a44ebd9;
the runtime contract uses C++20.

The 2,653-byte runtime overlay has SHA-256
85c7636f3fde20f15fc30039d9684c6488624520ef13b7742723dc7596f9ad2d
and applies after WP-390 with patch --fuzz=0. It uses joinable LV2 threads and
blocking sysThreadJoin, removes the internal second join during cleanup,
disables cancellation on the private C++ thread path, widens timeout arithmetic,
and prevents an expired finite wait from becoming LV2's infinite zero timeout.

## Contract result

| Check | Host | Cell PPU in RPCS3 |
|---|---:|---:|
| Threads created / joined | 4 / 4 | 4 / 4 |
| Protected increments | 16,384 / 16,384 | 16,384 / 16,384 |
| Critical-section overlaps | 0 | 0 |
| Once calls | 1 | 1 |
| C++ TLS checks / destructors | 4 / 4 | 4 / 4 |
| Distinct worker IDs | 4 / 4 | 4 / 4 |
| Promise/future values | 4 / 4 | 4 / 4 |
| Shared-mutex updates | 4 / 4 | 4 / 4 |
| Recursive mutex | pass | pass |
| Condition signal/wait | pass | pass |
| Finite timed wait | pass | pass |
| std::async / yield | pass | pass |
| API errors | 0 | 0 |
| Semantic hash | 70122d8da7ca2086 | 70122d8da7ca2086 |

Observed build artifacts:

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| private libpthread.a | 1,094,492 | de6709342d1cecf054937ae6a0772cf58a9fb7c8cb6353ab47d8819f8419b560 |
| libopenmw_ps3_gthread.a | 800,788 | 88885d17c923718d1a0354bd1dfbc9999cf9dcbdfc5a3370a09aa746138b0c65 |
| host contract | 59,736 | 4b99374c0b16b73111646c906564279880e4b24bc7bea3d63fab11282f60e71b |
| unstripped PPU ELF | 3,083,936 | 43a6ed1c7e6034b2d8c2ef8f5257db521738d05dc23a9a8496dcc5723368bc8d |
| packaged linked ELF | 465,032 | 95ec42a84db91fdb6d5cc188e96b8538911e5ceb41d6b7efc92b99a4788ddcf7 |
| EBOOT | 130,432 | 85e07602e94a06dfd2f8d39ac850568eea26c0855b9e9c0bb021d563eee46c8a |

ppu-size reports 300,398 text, 11,384 data, and 271,488 BSS bytes for the
unstripped contract ELF. Source and build paths are present in debug data, so
the private archive and unstripped ELF hashes are observations, not claims of
path-independent bit reproducibility.

Pinned RPCS3 0.0.42-19745-2dc6cf01 completed with zero guest failures. Evidence
SHA-256 values are:

| Evidence | SHA-256 |
|---|---|
| TTY.log | eae885484b1f4c1ce668f88c8cabe7d90d2081bea8b4dd01cd57d915ab978d49 |
| RPCS3.log | a94cf5c3676fadb01a78bc42cc356e4562f5c7e34701930416076ecaf53f737d |
| result.txt | 4fba964a627f59701df6cf09ad2fe5aee9d3808318e0d276ddc7ed662e9ae2c1 |
| guest result | b8615bfd39f2a3a728206ae1056436f591ce6c9559c9947e812669b82b9c9f2c |

The final syscall summary reports five thread starts and five native joins,
10,137 semaphore posts, 8,697 semaphore waits, and zero semaphore try-waits,
thread yields, thread-priority queries, or semaphore-value queries. The high
blocking semaphore counts come from PTE mutex/condition implementation and do
not reintroduce the rejected polling path.

RPCS3 records one CELL_ESRCH from PSL1GHT/newlib shared-memory cleanup after the
success marker and all joins; it is not a sys_ppu_thread_join failure. The same
shutdown sequence also closes standard descriptors twice. These lines remain
captured as emulator/runtime cleanup noise and are not hidden.

The repository regression gate also passes 14/14 Release tests and 14/14
ASan/UBSan tests. The established Cell C++20, Move, and native pre-game probes
all rebuild successfully with the pinned PPU toolchain.

## Open gate

PTE still produces legacy pointer/integer-width, OSAL atomic-pointer, and kernel
object-name truncation warnings. POSIX cancellation is intentionally unavailable
through this private std::thread route. Production acceptance requires
resolving reachable warnings and passing representative OpenMW contention and
frame-time tests.

Reproduce with scripts/test-gthread-wp395.sh, package with
scripts/package-gthread-probe.sh, and collect evidence with
scripts/run-probe-rpcs3.ps1 -ProbeKind gthread. No physical-PS3 check is
required yet.

Not claimed: a target ICU runtime pass, production engine-thread suitability,
general POSIX cancellation, physical-console timing, final linked-game
footprint, or 720p/60 performance.

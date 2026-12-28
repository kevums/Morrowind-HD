# WP-455 pinned Cell SQLite3 native VFS runtime certificate

Status: exact host and native PPU/RPCS3 SQLite contracts passed; real OpenMW
Cell configuration and generation complete, and its native VFS target compiles;
the generated engine graph compile/link remains the next boundary

## Pinned source and policy

SQLite is pinned to the official 3.41.1 amalgamation 3410100. The
2,622,725-byte archive from
`https://www.sqlite.org/2023/sqlite-amalgamation-3410100.zip` has SHA-256
`df0d54bf246521360c8148f64e7e5ad07a4665b4f902339e844f4c493d535ff5`
and SHA-512
`7de291709e88fffc693cf24ac675950cfc35c1bf7631cfea95167105720a05cf37fb943c57c5c985db2eeaa57b31894b3c0df98a7bd2939b5746fc5a24b5ae87`.
SQLite is public domain; the upstream header contains its copyright disclaimer
and blessing. No archive, extracted source, or built SQLite library is stored
in the repository.

The target is a static serialized build with pthread mutexes and a custom OS
layer. Its policy defines `SQLITE_OS_OTHER=1`, `SQLITE_THREADSAFE=1`,
`SQLITE_OMIT_WAL=1`, `SQLITE_MAX_MMAP_SIZE=0`, `SQLITE_TEMP_STORE=2`, and
`SQLITE_OMIT_LOAD_EXTENSION=1`. The only amalgamation modification selects
SQLite's existing pthread mutex backend when
`OPENMW_PS3_SQLITE_PTHREAD_MUTEX` is defined. Upstream's compile-time WAL and
mmap stubs intentionally leave parameters unused, so that one warning class
is suppressed while all other amalgamation warnings remain fatal.

## OpenMW call surface and VFS

OpenMW's navigation database requires open/close, prepare/finalize, statement
step/reset/clear, integer/int64/double/text/blob bind and column operations,
transactions, errors, row-change counts, persistence, page-size and maximum
page-count pragmas. It does not request WAL.

The tracked VFS maps file operations to POSIX calls on the host and native LV2
`sysFs` calls on Cell. It uses PS3 time, sleep, and randomness, supports
SQLite's delete-journal lifecycle, zero-fills short reads, loops partial
writes, and reports a 4 KiB sector. A bounded in-process path registry
implements shared/reserved/pending/exclusive lock transitions and proves
writer exclusion between two SQLite connections. This is the intended scope
for one PS3 title process; cross-process database sharing is not certified.

## Runtime contract

| Check | Host | Cell in RPCS3 |
|---|---:|---:|
| Static policy and exact 3.41.1 identity | pass | pass |
| Serialized pthread mutex backend | pass | pass |
| Native VFS registered as default | pass | pass |
| In-memory SQL and 64-bit value | pass | pass |
| Persistent file and raw SQLite header | pass | pass |
| Commit, rollback, reopen, typed row | pass | pass |
| Two-connection writer exclusion | pass | pass |
| Integrity check and invalid-SQL path | pass | pass |
| Delete, shutdown, and memory cleanup | pass | pass |
| Semantic hash | `dc49b6d33fa9ce49` | `dc49b6d33fa9ce49` |

The exact result reports version 3041001, page size 4096, one committed row,
and all contract fields set to one. Startup levels zero through five are
separately built and proven to return `passed=0`; only level six can issue the
certificate. The guest result is exported through
`/dev_hdd0/tmp/openmw_ps3_wp455_sqlite.txt`.

## Observed clean artifacts

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Host `libsqlite3.a` | 1,690,268 | `cdaa7386e4d34ba298563028aad4fbea450144a2272f6ee8fb7a480abbf4f81e` |
| Cell `libsqlite3.a` | 1,920,866 | `cb68fed9c0ca0f3becd1bd418017e92275f290d279f89ee8b3ff877982be8608` |
| Host contract | 1,027,160 | `67208bd1de7b64bda4d2b70a3705e410a14a4bb5e1972e90aa613fb87241f59a` |
| Unstripped PPU contract | 2,059,520 | `16888706f6f25778af3344d597f0d82c1d98ce3d1510628439150ae6cc87e467` |
| Packaged linked ELF | 1,261,192 | `63d4a7c9bfcd0d87ce86bad93e5587549d220362afce21a536228b71666c3cfd` |
| EBOOT (accepted current SELF pack) | 605,056 | `78e4e8831bb8b54e391d38e72759e9c73c8b0ce12d74d6edda7d61d07a76d95a` |
| OpenMW native VFS archive | 109,088 | `0a4aac82e705bd94785158e45338164f9f69ba75ce819077e4cab640ab616ec3` |

`ppu-size` reports 1,181,854 text, 25,152 data, and 289,472 BSS bytes,
1,496,478 total. The gates are BSS below 512 KiB and total below 2 MiB.
Artifact hashes are observations rather than path-independent reproducibility
claims; SELF encryption is randomized.

## Real OpenMW configure boundary

A fresh cross-configure of OpenMW 0.51.0 commit
`f4bec41444214a7903bebd178389ca22ca13f646` finds SQLite 3.41.1 from the
exact Cell prefix. It requires the external runtime certificate, wires the
LV2 VFS with the exact WP-395 pthread headers/archive plus `rt` and `lv2`, and
generates the complete selected OpenMW target graph. The bounded overlay also
defines `USRDIR` staging paths for Generic/Cell. The generated
`openmw_ps3_sqlite_vfs` target compiles and archives successfully.

The accepted 5,643-byte configure log has SHA-256
`2e1d31c7b88d7bfe57fa4132da11870e3b54117a71f42e5249d216ccf909c0dc`.
This proves configuration and the VFS target, not the complete engine build.

## RPCS3 evidence and regression

RPCS3 0.0.42-19745-2dc6cf01 completed the reproduced EBOOT in four isolated
runs with a 60-second cap. Every pass reports `timed_out=false`,
`probe_completed=true`, `guest_failures=0`, version 3041001, 4 KiB pages,
one row, and semantic hash `dc49b6d33fa9ce49`. Passing ignored evidence
directories are `reports/runtime/wp455-final-rpcs3-1` through `-4`.

The 341-byte accepted `result.txt` has SHA-256
`289e61b2d0732f367d1d7ac5c7443af0ab8edbfa89f9cbf1e577647b927a292d`.
The 230-byte guest result has SHA-256
`4753d3d816a940aec37ada8e2da12e0e62e705b229ae3c4c47120348e90c4f10`.
Both files are byte-identical across all four passes.

The cumulative host suite passes 17/17 in Release and 17/17 with ASan/UBSan:
the fourteen prior ordinary tests, the legal GOTY asset audit, the WP-450 Lua
contract, and this SQLite contract.

Reproduce with `scripts/test-sqlite-wp455.sh`, prove the real OpenMW boundary
with `scripts/probe-openmw-sqlite-wp455.sh`, package with
`scripts/package-sqlite-probe.sh`, and collect emulator evidence with
`scripts/run-probe-rpcs3.ps1 -ProbeKind sqlite`.

No physical PS3 check is required for this dependency correctness gate. Not
claimed: power-loss durability, cross-process locking, physical-storage
performance, complete component/sol3 compilation, full engine link, final
engine memory, gameplay save behavior, physical-console timing, 720p/60,
1080p/30, Move/camera behavior, or frame-packed stereo performance.

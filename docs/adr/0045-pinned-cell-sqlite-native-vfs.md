# ADR 0045: Pinned Cell SQLite runtime and native VFS

- Status: accepted
- Date: 2026-08-15
- Work package: WP-455

## Context

After WP-450 cleared standard Lua, OpenMW 0.51.0 stopped at SQLite3. OpenMW
uses SQLite for the navigation-mesh database, including prepared statements,
typed integer/double/text/blob values, transactions, page-size and maximum-page
configuration, and persistent reopen. The upstream fallback is SQLite 3.41.1
amalgamation 3410100.

SQLite's Unix VFS cannot compile against the current PSL1GHT/newlib surface:
it assumes APIs such as `ioctl` and Unix advisory file locking that are not
available. Selecting `SQLITE_OS_OTHER` removes that assumption, but upstream
then selects no-op mutexes unless the platform supplies a mutex policy. Neither
no-op threading nor an in-memory-only database satisfies the engine contract.

## Decision

Pin the official 2,622,725-byte SQLite 3.41.1 amalgamation archive with
SHA-256 `df0d54bf246521360c8148f64e7e5ad07a4665b4f902339e844f4c493d535ff5`
and the SHA-512 already pinned by OpenMW. Build a static serialized runtime
with pthread mutexes, `SQLITE_OS_OTHER=1`, DELETE journals, memory-backed
temporary storage, and no WAL, loadable extensions, or memory mapping.

Apply one bounded amalgamation patch: when
`OPENMW_PS3_SQLITE_PTHREAD_MUTEX` is defined, select SQLite's existing pthread
mutex backend even though the OS layer is custom. Link the exact pthread
runtime certified by WP-395.

Provide a native VFS that uses POSIX calls on the host and LV2 `sysFs` calls
on Cell for open, close, seek, read, write, truncate, sync, stat, delete, and
access. Use PS3 time, sleep, and random services on Cell. Register this VFS as
the default through `sqlite3_os_init`. Maintain a bounded in-process path-lock
registry supporting SQLite shared, reserved, pending, and exclusive lock
transitions. Cross-process database sharing is deliberately unsupported; the
navigation database is owned by one title process.

Require `OPENMW_PS3_SQLITE_RUNTIME_CONTRACT_PASSED=ON` during the Cell engine
configure. Wire SQLite, the native VFS, the pinned pthread archive, `rt`, and
`lv2` into the generated component graph. Define explicit `USRDIR` install
paths for Generic/Cell because upstream's Unix and Windows path branches do
not run for this target.

## Consequences

Release and ASan/UBSan cumulative host suites pass 17/17, including the
WP-450 Lua contract. Diagnostic startup levels zero through five all fail
closed. Host and Cell validate SQLite 3.41.1 identity,
serialized pthread mutexes, default VFS registration, in-memory SQL,
persistent create/commit/rollback/reopen, all required typed values, the raw
SQLite header, 4 KiB page size, two-connection writer exclusion, integrity
checking, invalid-SQL handling, deletion, shutdown, and memory cleanup. Both
produce semantic hash `dc49b6d33fa9ce49`.

The Cell contract occupies 1,181,854 text, 25,152 data, and 289,472 BSS
bytes: 1,496,478 total, below the 512 KiB BSS and 2 MiB total gates. Four
isolated RPCS3 launches complete with zero guest failures and byte-identical
results. A fresh OpenMW 0.51.0 Cell configure completes generation, asserts
the PS3 staging paths, and compiles the native VFS integration target.

SQLite is public domain. No upstream archive, extracted source, or built
library is vendored. The repository retains the bounded mutex patch, VFS,
engine integration patch, contracts, and provenance.

The contract does not prove power-loss behavior, cross-process locking,
physical-storage performance, the complete OpenMW component compile/link,
final engine memory, gameplay save behavior, or physical-console timing. No
physical PS3 run is required at this dependency boundary; durability and
storage timing require later hardware integration tests.

## Revisit trigger

Re-run WP-455 if SQLite, OpenMW's SQL call surface, mutex runtime, VFS,
journal policy, temp-store policy, filesystem APIs, page-size policy, engine
link graph, or target compiler changes. Add WAL or mmap only after a concrete
engine requirement and PS3-correct shared-memory/file-lock implementation
exist.

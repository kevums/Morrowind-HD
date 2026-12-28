# ADR 0033: Pinned pthread ABI fix and gthread direction

- Status: accepted
- Date: 2026-08-14
- Work package: WP-390

## Context

WP-380 proved that the Cell toolchain can link a C pthread archive but that its
libstdc++ was built with the single-thread gthread backend. ICU and OpenMW need
real C++ mutex, condition-variable, once, TLS, and thread behavior, so the C
runtime below that boundary must be understood before adding a gthread layer.

The installed pthread came through `ps3libraries` commit
`5871f58034fe16438741812302c9d2cfa1be8ca2`. Its install script downloads the
moving `pthread-emb-ps3` `master`, so the installed archive has no sufficient
source pin. Its installed `pthread.h` is byte-identical to commit
`cf4111050d03b5a580832c58ca98adbee508a07e`, but that does not prove that every
installed object came from that commit.

The installed archive passes create/join, mutex exclusion, once, TLS,
condition signal/wait, recursive mutex, rwlock, trylock, and yield execution in
RPCS3, but corrupts every non-null `pthread_join` return value. The candidate
source stores a 64-bit `void*` through `int*`:

```c
*(int *)value_ptr = tp->exitStatus;
```

On 64-bit big-endian Cell this writes the high 32 bits of the caller's pointer.
The same defect is concealed by a 32-bit or little-endian validation target.
The source also implements cancellable semaphore waits and thread joins by
polling with try-waits, priority queries, and yields. A tiny four-thread
contract consequently produces thousands of those syscalls.

## Decision

Pin the exact `pthread-emb-ps3` commit archive by byte length and SHA-512. Apply
the tracked `wp390-cell-join-value.patch`, which assigns the `void*` without an
integer cast. Build the archive in a stable no-space temporary path because the
upstream `ppu_rules` dependency generator does not quote its working directory.
Do not install the result over the toolchain copy; point each audited target at
the curated include and archive paths explicitly.

Accept this patched PTE build as a correctness bridge only. It may back the
next bounded gthread/libstdc++ supplement and ICU audit, provided the supplement
supplies actual C++ runtime behavior and does not merely define
`_GLIBCXX_HAS_GTHREADS`. It is not yet the production engine-thread runtime.

Before engine acceptance, replace or strictly bound PTE's polling wait paths
with native blocking LV2 primitives, disable cancellation where the bridge can
do so safely, and audit the remaining 64-bit pointer/integer compiler warnings.
If adapting PTE costs more than a small compatibility surface, implement the
gthread backend directly over PSL1GHT/LV2 synchronization primitives instead.
Either route must preserve the WP-390 semantic hash and pass representative
frame-time contention tests.

## Consequences

The pinned, patched host and Cell contracts produce the same semantic hash,
`a5d63ae2e85497b2`. RPCS3 reports four created/joined workers, all four exact
join values, 16,384 protected increments, zero overlaps, once count one, four
TLS checks and destructors, four distinct workers, successful condition,
recursive-mutex and rwlock behavior, expected trylock busy status, yield, and
zero API errors.

Correctness does not close the performance gate. The certified RPCS3 run logs
6,165 thread yields, 6,165 semaphore-value queries, 3,184 semaphore try-waits,
and 2,990 PPU priority queries for this small probe. These counts are emulator
instrumentation, not physical-PS3 timing, but they directly confirm the polling
source paths and are enough to reject unbounded production use.

The rolling baseline retains only the 571 KiB compressed archive, overlay,
contract, scripts, and certificate. Expanded/build trees stay ignored, with
the PTE extraction outside the space-bearing repository by default.

No physical-console request is needed for this gate. The ABI defect is
source-level and the corrected Cell executable reaches the full semantic end
marker in RPCS3. Physical timing becomes relevant only if a polling-based
candidate survives the later representative workload gate.

## Revisit trigger

Re-run WP-390 if the source commit, archive, overlay, compiler, PSL1GHT, pthread
headers, synchronization implementation, or contract changes. Reconsider this
decision after the first real gthread supplement, the resumed ICU build, and a
contention benchmark representative of OpenMW's frame jobs.

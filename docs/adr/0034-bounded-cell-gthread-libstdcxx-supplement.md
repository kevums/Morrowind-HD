# ADR 0034: Bounded Cell gthread/libstdc++ supplement

- Status: accepted
- Date: 2026-08-14
- Work package: WP-395

## Context

The pinned Cell GCC 13.2.0 toolchain reports the single thread model. Its
libstdc++ headers can expose C++ threading only when a real gthread backend is
present, and its libraries do not contain the corresponding std::thread,
condition-variable, future, or C++ TLS implementation objects. Defining
_GLIBCXX_HAS_GTHREADS alone therefore compiles declarations but cannot provide
the required runtime.

WP-390 established a source-pinned PTE pthread substrate and fixed its
big-endian 64-bit join-value corruption. It also rejected the substrate's
polling join and cancellable-wait paths for unbounded production use. ICU 70.1
is a C++11 consumer, while OpenMW is a C++20 consumer, so a bridge has to
support both language surfaces and preserve the tested C and C++ semantics.

## Decision

Pin the six required GCC 13.2.0 runtime sources to peeled source revision
c891d8dc23e1a46ad9f3e757d09e57b500d40044: thread.cc, mutex.cc,
condition_variable.cc, future.cc, compatibility-thread-c++0x.cc, and
atexit_thread.cc. Verify every source by SHA-256, compile them with the pinned
Cell compiler, and retain them as a private static supplement. Do not replace
the installed target libstdc++.

Provide a target-only bits/gthr-default.h that maps PTE's struct pthread_t into
a stable comparable gthread handle and implements the mutex, recursive mutex,
condition, once, TLS, thread, join, detach, identity, and yield entry points
expected by libstdc++. Compile the adapter with both GNU C++11 and GNU C++20.

Apply a bounded WP-395 PTE overlay after the WP-390 ABI overlay. The new overlay:

- creates joinable LV2 threads and joins them with blocking sysThreadJoin;
- destroys PTE bookkeeping after the native join instead of joining twice;
- disables POSIX cancellation on the private std::thread path, allowing PTE
  condition waits to block instead of entering its cancellation polling loop;
- widens relative-time and microsecond conversions to 64 bits; and
- maps an expired finite timeout to one microsecond because LV2 interprets a
  zero semaphore timeout as an infinite wait.

The build remains private and explicitly linked. PTE is accepted here only as a
bounded compatibility substrate for dependency bring-up.

## Consequences

The host and Cell contracts produce semantic hash 70122d8da7ca2086. They
exercise four workers, 16,384 protected increments, mutex and recursive/shared
mutex behavior, condition signal and finite timeout, once, C++ thread_local
destruction, thread IDs, promises/futures, std::async, join, and yield.

RPCS3 0.0.42-19745-2dc6cf01 reaches the complete success marker with zero guest
failures. Its syscall summary contains five PPU starts and five native joins.
It contains no semaphore try-wait, thread-priority query, semaphore-value query,
or thread-yield polling calls. Semaphore wait/post counts remain high because
PTE implements ordinary mutex/condition behavior over semaphores; those counts
do not imply the rejected polling loop.

RPCS3 logs one unrelated PSL1GHT/newlib shutdown CELL_ESRCH while freeing an
already-freed shared-memory object, after the WP-395 end marker and after all
five successful joins. This is not classified as a thread join failure, but it
is retained in the evidence rather than described as an error-free emulator
log.

The supplement closes the thread-runtime prerequisite for resuming the pinned
ICU target runtime contract. It does not establish production engine-thread
suitability. PTE still emits legacy 64-bit pointer/integer, OSAL atomic-pointer,
and kernel-name truncation warnings. Archive bytes also contain build-path
debug information, so observed hashes are evidence for one build, not a
bit-reproducibility promise.

No physical-console request is needed for this gate. Source selection,
cross-compilation, blocking syscall selection, and the semantic runtime
contract are answerable in RPCS3. Physical timing is required later if this
bridge survives a representative OpenMW contention and frame-time gate.

## Revisit trigger

Re-run WP-395 if the GCC source revision, any of the six source bytes, PTE
revision, either PTE overlay, gthread adapter, Cell compiler, PSL1GHT, or
contract changes. Replace this decision before production acceptance if the
remaining warnings affect reachable behavior, cancellation becomes required,
or representative workloads show unacceptable synchronization cost.

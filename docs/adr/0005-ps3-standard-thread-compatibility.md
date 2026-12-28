# ADR-0005: Use a bounded PSL1GHT standard-thread compatibility layer

- Status: accepted for WP-010 evaluation
- Date: 2026-08-13
- Work package: WP-010

## Context

The pinned GCC 13.2 candidate provides C++20 language and library headers, but
its target libstdc++ was configured with the single-thread `gthr` backend.
Consequently `-pthread` is unsupported and the native `<thread>`, `<mutex>`,
and `<condition_variable>` interfaces are absent even though PSL1GHT exposes
the corresponding LV2 PPU thread primitives.

## Decision

For WP-010, place a PS3-only compatibility include directory ahead of the
toolchain headers. It implements the subset used by the capability probe in
terms of PSL1GHT `sysThread`, `sysMutex`, and `sysCond` calls. No upstream
OpenMW or OpenMW-VR source is changed.

This is a candidate porting layer, not evidence that the bundled libstdc++ is
fully thread-aware. The condition-variable implementation binds to its first
mutex, and only the implemented API subset is supported.

## Consequences

- The probe can exercise real PPU threads, mutexes, recursive mutexes,
  condition variables, thread-local storage, and sleep calls in RPCS3 and on a
  console.
- Static initialization, allocator internals, locale internals, exception
  machinery, and other libstdc++ global state may still have been built under
  single-thread assumptions. Full engine concurrency remains a later gate.
- Any OpenMW subsystem needing an unimplemented standard-thread API must extend
  the layer with a targeted test or trigger a rebuilt multithreaded libstdc++.

## Verification

The linked probe must run to completion, including its global destructor, in
RPCS3 and then on real hardware. Runtime results retain their evidence label;
missing records are failures rather than being downgraded to compile-only.

## Revisit trigger

Replace this layer if a reproducible PS3 toolchain supplies a validated
multithreaded libstdc++ backend, or if engine integration exposes unsafe
single-thread assumptions that cannot be bounded locally.

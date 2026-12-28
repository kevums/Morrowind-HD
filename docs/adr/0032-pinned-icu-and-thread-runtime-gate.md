# ADR 0032: Pinned ICU and Cell C++ thread-runtime gate

- Status: accepted
- Date: 2026-08-14
- Work package: WP-380

## Context

The native-RSX dependency audit reaches OpenMW's required ICU `uc`, `i18n`,
and `data` components. OpenMW 0.51's bundled fallback pins ICU 70.1 and applies
`extern/icufilters.json`; retaining the same revision and filtered data avoids
silently changing its localization behavior or accepting ICU's full data
footprint.

ICU is not a target-only library. A cross build first needs matching native
70.1 tools and data, then uses that build through `--with-cross-build`. The
generated ICU configure scripts also mishandle this workspace's space-bearing
Windows path, so the audit needs a stable, temporary no-space alias without
moving or duplicating the repository.

The pinned Cell toolchain contains a real portlibs `libpthread.a`, but its
libstdc++ was produced with `Thread model: single`. Its target
`bits/c++config.h` leaves `_GLIBCXX_HAS_GTHREADS` undefined and its selected
`gthr-default.h` is the no-op single-thread implementation. ICU 70.1 requires
real `std::mutex`, `std::condition_variable`, and once semantics. OpenMW and
OpenMW-VR also use the C++ concurrency API throughout their engine paths, so
an ICU-only workaround would conceal a wider runtime defect.

## Decision

Pin the exact `release-70-1` archive by its upstream MD5 and locally recorded
SHA-256/SHA-512. Build the Linux host copy statically with OpenMW's exact data
filter and with shared libraries, tests, samples, `icuio`, and extras disabled.
Configure the big-endian Cell PPU copy with matching host tools, target tools
disabled, and the portlibs pthread include/library paths. Supply
`icu_cv_host_frag=mh-linux`: ICU has no PS3 host fragment and documents
`mh-linux` as its generic starting point; the selected static-only features
are verified by configure rather than treating PS3 as Linux.

Classify the expected PPU compile stop as a thread-runtime gate only when all
of these facts agree:

- the compiler reports `Thread model: single`;
- ICU configure reports big-endian and links `pthread_attr_init` from
  `libpthread`;
- compilation stops in ICU `umutex.h` because `std::mutex` is absent.

Do not define `_GLIBCXX_HAS_GTHREADS` over the single backend, and do not add
no-op or ICU-private locking shims. First validate the existing target pthread
implementation through a PPU/RPCS3 behavioral contract. Then provide a real
gthread/libstdc++ threading layer backed by that implementation and rerun the
same ICU audit. This is a toolchain-runtime prerequisite for ICU, OSG, and the
engine, not an ICU source-port exception.

Keep the 67.3 MiB compressed source archive ignored as a reproducibility
cache. Remove the approximately 357 MiB extracted and build trees after the
certificate is recorded so the rolling baseline stays compact.

## Consequences

The matching host ICU 70.1 build completes and produces filtered static
`libicuuc.a`, `libicui18n.a`, and `libicudata.a`. The unmodified target
configure completes, identifies `powerpc64-ps3-elf` as 64-bit big-endian, and
successfully finds portlibs pthread. The target build then fails at the first
real C++ concurrency use in `common/umutex.h`, exactly matching the compiler's
single-thread runtime declaration.

The failure is now bounded below ICU source and above pthread C linkage. It
does not certify target ICU archives, OpenMW configuration, localization,
performance, memory budgets, or hardware execution. No physical-PS3 test is
requested: RPCS3 can validate the next pthread contract before any question
that depends on camera, Move, display timing, or console-only behavior.

## Revisit trigger

Re-run the audit after the pthread contract passes and a real C++ thread
runtime is supplied. Also rerun it if ICU, the data filter, compiler,
libstdc++, pthread archive, host fragment, or build flags change.

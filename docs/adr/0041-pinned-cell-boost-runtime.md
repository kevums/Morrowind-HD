# ADR 0041: Pinned Cell Boost runtime

- Status: accepted
- Date: 2026-08-14
- Work package: WP-435

## Context

After WP-430 completed the static OpenSceneGraph plugin surface, OpenMW's
next configure boundary required Boost 1.70 or newer with the compiled
Iostreams and Program Options components. OpenMW itself pins Boost 1.75.0 in
its dependency automation. The PS3 toolchain does not supply Boost, its PPU
compiler rejects Boost.Build's injected `-pthread`, and its newlib/libstdc++
thread support is available only through the bounded WP-395 pthread/gthread
supplement.

Boost.Iostreams also builds its mapped-file backend unconditionally even
though PSL1GHT has no `sys/mman.h`. OpenMW uses Iostreams only for custom debug
stream sinks and buffers; it does not use mapped files or Boost compression
filters. Program Options is used throughout configuration and executable
startup code and cannot yet be removed from the runtime link.

## Decision

Pin Boost 1.75.0 archive SHA-256
`aeb26f80e80945e82ee93e5939baebdca47b9dee80a07d3144be1e1a6a66dd6a`.
Build only static `boost_iostreams` and `boost_program_options` for Cell. Omit
the unused Iostreams compression and mapped-file translation units on Cell;
desktop source behavior remains unchanged.

Guard the Boost platform and pthread declarations with `__lv2ppu__`. Compile
against the WP-395 gthread override and pthread headers. Use a compiler
wrapper that removes only the unsupported exact argument `-pthread`; retain
Boost.Build's `threading=multi` contract and all other compiler arguments.

Force the final Cell Boost compile dialect to `gnu++20`, matching the OpenMW
PPU target. A strict `c++20` Boost build and the target's `gnu++20` consumers
selected different `boost::iostreams::stream_offset` ABI spellings and
produced incompatible `seek(long, ...)` versus `seek(long long, ...)`
symbols. The contract requires the latter symbol before linking.

Accept the runtime only if exact host and Cell contracts cover Program
Options command-line/config parsing and error handling, compiled Iostreams
file-descriptor I/O, Boost version/platform/thread macros, deterministic
semantic output, package creation, and repeated RPCS3 execution.

## Consequences

The clean host Release and ASan/UBSan suites each pass 16/16. The Cell probe
reports 1,229,943 text, 40,248 data, and 272,488 BSS bytes: 1,542,679 total,
below the WP-435 512 KiB BSS and 3 MiB total gates. Host and Cell share
semantic hash `c0ca5cb1a89e08b1`.

Four isolated RPCS3 launches of the final EBOOT complete with zero guest
failures and real guest file-descriptor I/O. A fresh real OpenMW Cell
configure accepts Boost 1.75.0, both required component packages, and the
static C++ runtime variant. Its next dependency boundary is MyGUI.

This closes Boost source selection, target configuration, ABI, link, and
emulated runtime semantics. It does not close the full OpenMW link, final
engine memory, MyGUI, SDL, Lua, physical-console timing, or any target
resolution/frame-rate gate.

No physical PS3 run is required for this dependency-semantic gate. Hardware
remains necessary for final memory and scheduling, native RSX frame time,
Move/camera tracking, and frame-packed 3D validation.

## Revisit trigger

Re-run WP-435 if Boost, the compiled component set, OpenMW's Boost usage,
compiler dialect, pthread/gthread runtime, static-runtime policy, or contract
changes. Re-enable a mapped-file or compression backend only when an OpenMW
runtime path demonstrably requires it and the missing Cell dependency is
implemented.

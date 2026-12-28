# ADR 0061: initialize the PS3 runtime before C++ global constructors

## Status

Accepted for WP-535.

## Context

WP-530 proved that the complete v0.74 SELF reached RPCS3's loader boundary but
never wrote the first statement in OpenMW `main`. The executable's entry
descriptor points to `._start`, which calls `._initialize`, `._init`, and the
legacy `.ctors` walker before calling `main`. That walker visits the table in
reverse, producing increasing GCC constructor-priority order.

The pinned components disagree about those priorities. GCC 13's libstdc++
iostream constructor uses priority 90, while PSL1GHT initializes `sbrk` at 103
and its syscall dispatch table at 104. Newlib 1.20.0 initializes the meta-lock
used by lazy libc locks at 105. The resulting first constructor calls into C++
runtime code before the heap, syscall dispatch, or Newlib lock exists.

Moving only the heap and syscall initializers exposed the next dependency
cleanly: v0.75 reached `_GLOBAL__sub_I.00090__ZSt3cin`, entered
`__cxa_atexit`, failed `_sys_lwmutex_lock` with `CELL_ESRCH`, and aborted.

## Decision

- Generate a fail-closed runtime prefix from the pinned PSL1GHT and
  ps3toolchain commits; never modify the installed SDK.
- Rebuild PSL1GHT's `sbrk` and CRT objects with priorities 80 and 81.
- Copy the pinned Newlib archive and deterministically rename only the
  `lib_a-lock_internal.o` constructor section from `.ctors.65430` (priority
  105) to `.ctors.65453` (priority 82).
- Link the prefix CRT, `libc.a`, and `librt.a` before the installed libraries.
- Pin baseline and generated hashes, member counts, source commits, and output
  section names in the prefix builder.

Priorities below 101 are reserved for implementation code. These functions
are the platform implementation runtime, so using that reserved range is
intentional. The final order is heap 80, syscall dispatch 81, Newlib meta-lock
82, then libstdc++ iostreams 90.

## Results

The v0.76 debug ELF remains 979,017,880 bytes and keeps exactly the v0.74
loadable sizes. Its SHA-256 is
`6f071cccbedee09f2bfcccef5fcd8e4f7d547e94bab2b0f1cdd95d6d686704c2`
across a no-op rebuild. The finalized package is 18,337,264 bytes with
SHA-256
`c7578eddfddff3e503fda2e3bb66f8fac2f52c99a6a7b0141bdd9cbc5bb9007f`.

The exact EBOOT reaches stages 1, 2, and 3 on RPCS3 0.0.30 and 0.0.42 under
static PPU interpretation: OpenMW `main`, `GameShell::begin`, and the native
pre-game loop are all observed. Both strict runs then time out without fatal
lines because no controller input is supplied.

## Consequences

The former pre-`main` stall is fixed and application entry is now
emulator-tested. The trace is not the production success marker: pre-game did
not return, renderer handoff and live gameplay remain unobserved, and no
physical-console claim is made. The next emulator diagnostic may exercise the
existing explicit pre-game automation path, but production artifacts must
continue to require real input and the unchanged success marker.

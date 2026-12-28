# WP-535 early PS3 runtime initialization evidence

WP-535 fixes the pre-`main` boundary found by WP-530. The exact executable
starts at the PSL1GHT CRT, runs legacy `.ctors` in reverse table order, and only
then calls OpenMW `main`. In the pinned baseline, GCC 13's priority-90
libstdc++ iostream constructor therefore ran before PSL1GHT initialized the
heap (103) and syscall dispatch (104), and before Newlib created its internal
meta-lock (105).

## Deterministic runtime prefix

The prefix builder verifies the pinned PSL1GHT and ps3toolchain commits and
reproduces the installed CRT plus selected archive members before changing
them. It assigns priorities 80, 81, and 82 to `sbrk_init`,
`__syscalls_init`, and `init_metalock`. The Newlib change is a one-member
`libc.a` override: only the constructor section name in
`lib_a-lock_internal.o` changes. The installed SDK remains untouched.

Two consecutive prefix builds produced the same outputs:

| Output | SHA-256 |
| --- | --- |
| early `lv2-crt0.o` | `0335bf2c502da7bba637276d9a38b6951bdf548beff0ab1d3fd84811af93e124` |
| early `librt.a` | `03e6b0b49ccebbc23568926812856c9dc60baa3d6613cde1b07053ea15e476f2` |
| early Newlib lock member | `b19128e9de995995275e73f4d376f6c363de7732d496e32c0801bbbff2ad67cd` |
| early `libc.a` | `2633cc09da7dab23409e5471237743ebc9fa8ee1466346e1a7ff4c151fd17e13` |

The final constructor table executes heap → syscall dispatch → Newlib
meta-lock → libstdc++ iostreams.

## Intermediate fault localization

The v0.75 intermediate changed only the heap and syscall priorities. RPCS3
0.0.42 then stopped stalling and aborted at 7.713 seconds. Symbolizing its call
stack showed libstdc++ iostream initialization registering an exit handler,
Newlib attempting to lazily allocate a recursive lock, and
`_sys_lwmutex_lock` rejecting the still-zero meta-lock with `CELL_ESRCH`.
This confirmed both the original diagnosis and the missing third initializer.

## Exact v0.76 artifact

The corrected debug ELF is 979,017,880 bytes with SHA-256
`6f071cccbedee09f2bfcccef5fcd8e4f7d547e94bab2b0f1cdd95d6d686704c2`
across a no-op rebuild. Its loadable text/data/BSS sizes are unchanged from
v0.74. The finalized two-file package is 18,337,264 bytes with SHA-256
`c7578eddfddff3e503fda2e3bb66f8fac2f52c99a6a7b0141bdd9cbc5bb9007f`;
the exact EBOOT SHA-256 is
`de783fa3ba9f76b73254487ce1705e2ec29c5515553911065e20fad5f42a5186`.

## Controlled result

The same EBOOT ran for 180 seconds under static PPU interpretation in RPCS3
0.0.30 and 0.0.42. Both versions recorded the identical ordered trace:

```text
main_entered,game_shell_begin,pregame_enter
```

There were no classified fatal lines and the global emulator configuration
hash remained unchanged. The strict runs timed out because they supplied no
controller input, leaving the application inside the intentionally interactive
native pre-game loop.

This is application-entry evidence, not a playable-game claim. Pre-game did
not return, the unchanged production success marker was absent, renderer
handoff and live gameplay were not observed, and no physical-console result is
claimed.

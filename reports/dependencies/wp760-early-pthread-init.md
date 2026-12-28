# WP-760 early pthread initialization and RPCS3 handoff evidence

WP-760 closes the cumulative executable's pre-`main` pthread failure and then
tests the same corrected EBOOT through the renderer handoff. The WP-755 image
reached application loading in RPCS3 but issued three invalid
`sys_mutex_lock`/`sys_mutex_unlock` operations from pthread-embedded and then
stopped. Symbolization mapped those calls to PTE's global locks. Its
default-priority `pthread_setup` constructor could run after GCC 13's
priority-90 libstdc++ iostream globals had already used pthread mutexes.

The new overlay assigns `pthread_setup` priority 83. The build script applies
the patch with zero fuzz and fails closed unless that exact constructor is
present. The resulting reverse-walk constructor table executes:

```text
heap(80) -> syscalls(81) -> Newlib meta-lock(82) -> pthread(83) -> iostreams(90)
```

The rebuilt pthread archive has SHA-256
`8aa89f82fcd2eb364587815f2dc8715d8720f28f29806dbe7672cf6a228f4850`.
The host and Cell gthread contracts pass with all four threads completing,
counter `16384/16384`, zero API errors, and semantic hash
`70122d8da7ca2086`.

## Exact cumulative artifact

The complete diagnostic ELF is 983,095,000 bytes with SHA-256
`76ea9bc6fd3430d9c6d1b59b2b777a50cec7d63befae59fa1ba47d408d736a0f`.
The exact EBOOT is 18,562,048 bytes with SHA-256
`2e1188928bc2fd931f28f1178f66f6f0277f611c266027fb7fa07d93b23bce7c`.
The v1.21 rolling package is 20,983,184 bytes with SHA-256
`58532fe50d811b549617289eecff33216591aaaf61d20dbfe6c6057d8f018e4c`.
It contains 351 generated runtime files and no owned game or mod content.

## RPCS3 result

The first corrected static-interpreter run proved application entry but
selected TES3MP without an endpoint, so the production session gate correctly
returned handoff stage 32 as zero. A test-only endpoint was then appended to
the staged config for the local official TES3MP 0.8.1 server. It was removed
after testing; the distributable package remains user-configurable.

The final repeat used the exact EBOOT above and passed in 25.226 seconds. The
official server admitted all three required data-file checksums, the guest
reported `session_ready=True`, and every native RSX setup stage through 27
returned one. The decisive markers were:

```text
OPENMW_PS3_GAME_SHELL_BEGIN ... native_rsx_device=1 native_rsx_sink=1
  frame_lifecycle=1 surface=1280x720 session_mode=1 tes3mp_ready=1
OPENMW_PS3_HANDOFF_STAGE schema=1 sequence=32 value=1
OpenMW version 0.51.0
No content file given (esm/esp, nor omwgame/omwaddon). Aborting...
Quitting peacefully.
```

Thus RPCS3 exercised the corrected pre-main runtime, official-server session
gate, adopted 1280x720 RSX context, native sink/lifecycle installation,
successful game-shell return, SDL device creation, and OpenMW engine entry.
There were zero classified fatal lines. OpenMW then exited normally because
the legal runtime-only package intentionally supplies no user-owned ESM.

The runner now recognizes the post-WP-745 stock handshake response as the
startup-ready boundary and has an optional renderer-handoff gate. It never
live-reads the handoff trace: a validation attempt showed that concurrent host
reads can freeze RPCS3 while the guest appends the file. Instead it waits five
seconds after the closed TES3MP marker and inspects the trace after stopping
RPCS3.

This is strong emulator evidence for the exact handoff that previously failed,
but it is not a physical-console or playable-world claim. The next checkpoint
is a WP-760 hardware run with startup and handoff traces, followed by an
owned-content world-frame test if the hardware boundary passes.

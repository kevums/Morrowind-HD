# WP-675 persistent SPU LZ4 navmesh-cache worker

WP-675 adds the first owned OpenMW PS3 SPU workload. One persistent SPU thread
decodes bounded raw LZ4 blocks for OpenMW's `Misc::decompress` path, which
`DetourNavigator::NavMeshDb` uses when reading compressed tile data. Compression
remains on the PPU. Inputs above 48 KiB, outputs above 96 KiB, initialization
failures, timeouts, protocol failures, and decode failures all return to the
unchanged `LZ4_decompress_safe` path. The fallback therefore preserves OpenMW's
existing error and size checks.

The worker is created lazily, owns fixed 128-byte-aligned PPU and SPU scratch,
blocks on signal notification between jobs, and uses DMA tag 3 plus user event
port 11 for completion. It has a two-second PPU timeout and is permanently
disabled after a runtime fault. Game-shell shutdown records request, byte,
fallback, failure, lifetime, and timing counters before joining and destroying
the worker. The worker uses one SPU; the existing GEM path requests five SPUs.
That exactly fits the six usable SPUs, but concurrent GEM/worker operation is
not yet physical-console evidence.

The host suites pass 25/25 in release and 25/25 under ASan/UBSan; the
renderer/evidence and content suites pass 227/227 and 22/22. The GCC 13 Cell
build produces a 7,714-byte SPU ELF whose `spu-size` section total is 152,573
bytes. The PPU controller/probe and the complete OpenMW application both link.
The exact full application is 979,602,848 bytes with a 51,544-byte GOT, leaving
13,992 bytes below the single-TOC ceiling.

RPCS3 0.0.42-19745-2dc6cf01 executes the `sprxlinker`-processed Cell probe with
the LLVM SPU decoder. One worker starts, completes 64 persistent jobs, decodes
and verifies 2,097,152 output bytes, rejects one oversize request, reports one
deliberately malformed LZ4 block, and stops cleanly. There are zero timeouts and
zero protocol failures. RPCS3's reported 17,025 worker microseconds is emulator
telemetry, not PS3 performance evidence.

The emulator probe uses a deterministic NAVM-pattern block; it does not load
the owner's GOTY navmesh database. No WP-675 game package was created. WP-660
v1.18 remains the hardware checkpoint, and its WP530 fallback trace remains the
required renderer-handoff input before a new physical test package is useful.

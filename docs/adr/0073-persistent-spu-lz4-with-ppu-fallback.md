# ADR-0073: Offload bounded navmesh LZ4 with a persistent SPU worker

- Status: accepted for source integration; physical coexistence pending
- Date: 2026-08-20
- Work package: WP-675

## Context

The port goal includes useful SPU acceleration, but the repository did not yet
own an SPU workload. OpenMW's navmesh database compresses and decompresses tile
records through `Misc::compression`; loading compressed tile data is isolated,
deterministic work with no RSX or OpenMW object ownership. LZ4 decompression is
therefore a suitable first workload, provided unsupported sizes and every
runtime fault retain the proven PPU implementation.

The pre-game GEM runtime requests five SPUs. A worker that consumes more than
one additional SPU would oversubscribe the six usable SPUs during gameplay.

## Decision

Create one persistent SPU thread lazily on the first eligible decompression.
Use fixed 48 KiB input and 96 KiB output caps, 128-byte-aligned PPU and local-
store buffers, a 128-byte control ABI, one DMA tag, one event port, overwrite
signal notification, and a two-second PPU wait. Serialize calls on the PPU so
there is exactly one in-flight job. Keep the worker alive between jobs and
explicitly join it at game-shell shutdown.

Implement the raw LZ4 block decoder in a portable C header shared by the SPU
worker and host tests. The bytewise match copy intentionally preserves LZ4's
overlap semantics. Embed the linked SPU ELF in the reusable PPU runtime archive
instead of loading an external file.

At OpenMW's `Misc::decompress` call site, use the SPU result only after a
successful protocol-complete decode. For an ineligible request or any worker
failure, record the reason and call the original `LZ4_decompress_safe` code.
Retain the original decoded-size and error checks. Disable the worker for the
rest of the process after an initialization, timeout, or protocol fault.

## Consequences

Eligible navmesh-cache loads can execute raw LZ4 decoding on one SPU without a
thread-create cost per tile. Oversize data and faults have an exact PPU escape
path, while malformed data retains OpenMW's existing exception behavior.
Compression remains on the PPU.

One worker plus GEM's requested five SPUs fits the platform limit by design.
The isolated RPCS3 test proves PPU/SPU creation, DMA, notification, decoding,
event completion, error handling, persistence, and shutdown. It does not prove
physical coexistence with GEM or a performance improvement on console. The
complete OpenMW Cell link proves integration but does not exercise owner GOTY
tile data in the emulator.

## Revisit trigger

After the WP-660 renderer trace is decoded and physical game startup is stable,
run with GEM active and collect `OPENMW_PS3_SPU_LZ4_END`. Compare worker and PPU
fallback counts plus navmesh-load timing. Adjust only the fixed caps if real
tile-size evidence justifies the local-store and PPU-memory tradeoff; retain the
single-worker and PPU-fallback contract.

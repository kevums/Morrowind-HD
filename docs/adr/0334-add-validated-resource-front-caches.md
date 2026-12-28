# ADR-0334: Add validated front caches to native world resources

## Context

Physical WP1206 testing established that frame-packed output, fixed HUD depth,
and stereo depth are correct, but exterior land and objects load very slowly
and overall frame rate is poor. WP1210 halved fixed-UI submissions. WP1211 then
timed the first 32 native-world callbacks and found that almost all measured
callback time was inside draw extraction and submission; backend sync and
end-of-callback finishing were negligible.

The native resource sink retains up to 4,096 geometry entries and 2,048 texture
entries. WP1060 bounded searches to the populated prefix, but every resident
hit still searched that prefix linearly. Stereo repeats nearly the same resource
sequence for the second eye, making those scans recurring PPU work.

## Decision

Keep the existing resident arrays, byte budgets, reference ownership,
modified-count invalidation, eviction rules, and linear searches authoritative.
Add an 8,192-slot direct-mapped geometry index and a 4,096-slot direct-mapped
texture index. Each 16-bit slot stores resident-array index plus one, for a
total fixed cost of 24 KiB.

A prospective geometry hit must revalidate geometry, primitive, position,
normal, texture-coordinate, color-array pointers, and all five OSG modified
counts. A texture hit must revalidate image identity and modified count. A
collision, stale index, or mutation falls through to the original linear scan;
successful fallback searches and uploads refresh the front index. Clearing the
resource cache clears both indices.

Expose lookups and validated hits in the resource-cache marker and in the
bounded WP1211 per-eye timing trace. Do not reduce terrain distance, distant
object budgets, water work, or stereo draw coverage.

Gate the 32-callback phase timer and its stdout flushes behind an RPCS3-only
sentinel. The hardware package deliberately omits that sentinel, so diagnostic
timing cannot consume startup PPU or I/O time during the physical comparison.

## Evidence

The warnings-as-errors host renderer test passes and proves that the second
identical draw hits both front caches. The complete Cell executable links with
all 585 imports, the inline save/restore audit passes, and the raw ELF retains
the expected `0x280c08` OPD size.

RPCS3 evidence in
`reports/runtime/wp1212-resource-front-cache-rpcs3-0001` passed every inherited
renderer gate and observed:

- 175 of 182 geometry requests (96.15%) on the validated front path;
- 175 of 182 texture requests (96.15%) on the validated front path;
- 90 left-eye and 90 right-eye world draws in the timed callbacks;
- all 108 expected distant-object instances;
- the existing 50% fixed-UI MRT submission reduction;
- 17,080,320 minimum available bytes against a 12,582,912-byte floor;
- zero fatal or `CELL_ENOMEM` lines.

The save-safe v2.24 package contains 406 files and excludes saves, Bethesda
masters, archives, and mod content.

## Consequences

The common resident-resource path is constant time while correctness remains
anchored by the original strong validation and fallback. The optimization
applies to mono and stereo rendering, with the largest expected benefit when a
second eye immediately reuses the first eye's resources. No visual quality or
coverage policy changed.

RPCS3's static-interpreter timings do not establish physical PS3 frame rate or
streaming latency. WP1212 therefore remains a hardware comparison package:
test frame-packed HUD/water/land integrity, settled exterior cadence, time to
stable nearby land, and time until distant objects stop appearing in waves.

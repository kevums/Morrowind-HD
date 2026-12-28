# ADR 0351: Accept PS3 constrained-stream bulk reads

## Status

Accepted into the rolling baseline.

## Context

WP1229 showed that all 42 cold distant texture misses are compressed DDS images and that the dominant reader cost is moving DDS payload bytes from constrained BSA streams into their final OSG image allocation. `ConstrainedFileStreamBuf` previously relied on the base `std::streambuf::xsgetn`, repeatedly refilling and copying an 8 KiB intermediate buffer and querying the backing file position on each refill.

## Decision

WP1230 adds a PS3-only `xsgetn` implementation. Small reads still use the existing 8 KiB buffer, preserving efficient DDS header access. Large reads first consume buffered bytes and then read the remaining constrained range directly into the caller's destination. The stream tracks the backing file position across underflow, direct reads, and seeks, while retaining range, EOF, and short-read behavior.

Two identical-config control traces and three candidate traces were compared by median because unrelated OSG graph construction varied substantially between RPCS3 runs. Every candidate decode total was below the better control, and all three correctness runs passed. Median decode time fell from 37,251.5 to 26,735 microseconds (28.23%), image-manager time from 66,470.5 to 58,477 microseconds (12.03%), and NIF-plus-image input work from 202,445 to 187,658 microseconds (7.30%). The complete resource-chain median improved from 279,199 to 277,295 microseconds (0.68%).

## Consequences

The PS3 bulk-read path remains in the rolling source. It changes no asset bytes, texture compression, dimensions, mip levels, cache policy, render policy, or quality setting. Ordinary save loading, exterior `(16,4)`, water, stereo/fixed UI, 108 distant instances, memory-floor, and fatal-line gates passed in all three candidate runs.

The WP1228/WP1229 timing probes were removed after validation. The accepted baseline was rebuilt without those markers. WP1230 remains emulator evidence, not physical-PS3 evidence, and no new hardware package was created while WP1216 cursor validation remains pending.

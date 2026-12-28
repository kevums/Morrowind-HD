# ADR 0250: Localize Census Office exhaustion to actor rendering

## Context

WP-1073 removed normal `CharGen*` compilation from the Census Office peak,
but ordinary object construction still exhausted memory before office entry.
WP-1074 therefore bracketed every rendering and physics insertion in `Seyda
Neen, Census and Excise Office` with both system-available memory and allocator
arena, used, free, top-releasable, free-chunk, and mmap metrics. It did not
change insertion order, cache capacities, actors, or content.

The accepted cold and warm runs used the established RPCS3 configuration and
the exact WP-1074 image. The cold run timed out only after collecting the
terminal boundary because LLVM compilation plus the high-volume trace exceeded
the runner window. Its measurement gate passed; it is not product-completion
evidence.

## Decision

Retain WP-1074 as measurement evidence, remove its active telemetry, and
restore the WP-1068 source before the next experiment.

This is true footprint exhaustion rather than an allocator-fragmentation-only
failure. The cold run began office insertion with 14,898,528 bytes of combined
system and allocator free memory and consumed 14,848,736 bytes before
`furn_log_04` failed. Only 49,792 combined bytes remained. The warm run began
with 14,954,576 combined bytes and consumed 14,910,560 before
`furn_com_rm_bench_02` failed, leaving only 44,016 bytes. At those boundaries
the allocator itself held only 8,832 cold and 3,056 warm free bytes.

Normal character rendering is the dominant measured owner. In both runs,
`chargen door guard` was the largest single insertion at about 5.20 MiB. The
door guard, captain, and class-choice actors together consumed about 7.71 MiB,
over half of the warm combined headroom consumed before failure. Performance
remained above the retained release threshold, so this result does not justify
reducing content or suppressing those actors.

The next boundary decomposes those three actor insertions across rendering,
mechanics/animation, physics, and Lua. It preserves the actor set and normal
insertion order and identifies the exact sub-owner before an optimization is
attempted.

## Consequences

The fragmentation-only hypothesis is closed, but office entry is not repaired.
The WP-1074 trace is not retained in the active image because it adds loaded
bytes and runtime logging without improving the product.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

# ADR 0249: Reject CharGen precompile as the Census Office memory fix

## Context

WP-1072's cold transcript showed ordinary `CharGenClassNPC` and
`CharGenDagger` compilation failures at the low-memory Census Office boundary.
WP-1073 moved all normal `CharGen*` script compilation to the first
`Imperial Prison Ship` entry, where the process still had about 34 MiB of
system memory available. It used the normal `ScriptManager::compile` path and
retained the resulting programs in the normal cache; no script or content was
suppressed.

The exact Cell image grew by 1,480 loaded bytes over WP-1068. The cold and
warm accepted runs used the same established RPCS3 configuration as WP-1072.
Two earlier launch attempts are excluded: one used a non-comparable legacy
profile and one used an RPCS3 copy with no firmware and never entered the
guest.

## Decision

Reject the CharGen precompile as an active memory optimization and restore the
WP-1068 source before the next experiment.

All 21 matching scripts compiled successfully in both accepted runs. The warm
run retained only 34,144 allocator-used bytes and consumed no additional
system page at the precompile point. It also eliminated CharGen compilation
failures from the office transcript. Nevertheless, the office began with
3,579,904 bytes available, 131,072 below WP-1068, and ordinary render-object
construction failed immediately. `furn_log_04` was the first failed object,
followed by the bench, class-choice furniture, rugs, tapestry, architecture,
and delayed activation. The run ended with 20 `std::bad_alloc` lines, four
ENOMEM lines, and a fatal `std::bad_alloc` without entering the office.

The cold run agreed and was worse: 3,186,688 bytes at the office, 16
`std::bad_alloc` lines, four ENOMEM lines, and three fatal-line matches.
Performance was not the problem: cold and warm simulation averages were
44.936 and 45.024 FPS, both above the retained release threshold.

The next boundary is a per-object Census Office insertion census. It records
allocator used bytes, total free bytes, top-releasable bytes, and system
available memory before and after each render insertion, beginning with
`furn_log_04`. This distinguishes true footprint exhaustion from heap
fragmentation before another optimization is attempted.

## Consequences

The script compiler is removed from the office peak, but that does not close
the office gate. Exact source, image, and runtime evidence remain as a
reproducible negative result; the experiment is not retained in active code.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Office entry, exterior population, ordinary
single-player, physical-PS3, and TES3MP gates remain open.

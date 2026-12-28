# WP1413: Bounded startup reference cache

WP1412 identified `Startup`, `BMStartUpScript`, and `MarkTRStartScript` execution
as 97.40% of its New Game startup bracket. WP1413 reduces repeated scans of
unloaded cell records while retaining these scripts and their original effects.
It changes no render policy, distant terrain, scheduler, AI, or quest code.
Observed script order nevertheless differs between the two executable builds;
the runtime comparison below explicitly records that limitation.

## Cache invariant and lifetime

The original PS3 lookup already scans reference names without interning all
world IDs or materializing unrelated cells. The new cache observes that same
NAME view without changing the reader position or the original comparison.
Only a complete, error-free scan publishes a cell's Bloom filter. Every name
the original static probe could accept is represented in the filter. Hash
collisions can cause an extra original scan; they cannot hide a matching name.

A definitely absent name skips only the static cell-record scan. Possible
matches retain the original parser, deleted/moved checks, plugin contexts, and
reference-number adjustment. Leased references are always checked afterward.
The outer cell-search order and already materialized cells remain unchanged.
Incomplete scans, early matches, exceptions, non-string IDs, nested collectors,
and allocation failure use the original path. Nested probes cannot replace a
slot while an outer collector holds a pointer to it.

The cache is scoped around the original five synchronous New Game startup
passes. Its pointer keys cannot survive between games. Keys include the cell,
context storage pointer, and context count. The direct-mapped table has 4,096
slots with 1,024 bits per slot, a 640 KiB payload ceiling, and a measured host
payload of 622,592 bytes (608 KiB), plus allocator overhead. Nothrow allocation
and scope cleanup preserve errno. Storage is released when the scope exits,
including exception unwinding. Normal gameplay does not retain the table.

One native counter record is written at scope exit to
`/dev_hdd0/tmp/openmw_ps3_w1413_reference_cache.txt`. Existing W1412 startup,
W1402 cell-load, W1375 New Game and W1372/W1374 GPU diagnostics remain available.

## Source and validation

The parent is the exact retained WP1412 nativepack-v2 identity. ROOT remains
parked at WP1350. The unchanged retained `worldimp.cpp` object reproduced
exactly. The original `worldmodel.cpp` and ESM3 `loadcell.cpp` archive objects
also reproduced exactly before editing. Three objects are rebuilt and 45 other
selected objects are retained, for 48 selected replacements.

The component archive has separate ESM3 and ESM4 objects both named
`loadcell.cpp.obj`. The initial preflight correctly stopped on that ambiguity.
The tools now match the unique name and original hash, require the intended
object to be the first matching archive member, and verify every ordered
archive payload after replacement. The ESM4 parser remains unchanged.

The host harness extracts the actual old and candidate lookup/probe functions
and original reference-number adjustment. Synthetic reader adapters exercise
them under ASan/UBSan. It passed 128,420 comparisons covering partial scans,
case handling, deleted/moved/leased references, plugin contexts, changed context
storage, failures, collisions, saturation, nested probes, and lifetime cleanup.
All 256 byte values were checked against the upstream case-insensitive equality
rule. Embedded NULs are covered. In the synthetic workload, original reference
probes totaled 5,302,245 versus 151,029 with the cache. This is a correctness and
algorithm test, not an owner-content or physical-console benchmark.

Desktop preprocessed tokens remain unchanged. All three complete baseline
archives reproduced before applying candidates. All 39 protected native build
inputs were restored. The independent audit rechecked 7,239 files, retained the
existing renderer/save/controller fixes, verified single shared cache and trace
objects, and accepted 585 imports with no inline save/restore branches.

Raw ELF SHA-256:
`5d54ee3592c35c108e6956b8d5e61e7dc5cce97d64a03186463fe2f5fbf6f02f`.
Linked ELF SHA-256:
`6e62b7153554b75edb1c9588abd702927aa131c9b9a796ee9bcd64f5451e73e6`.

## Closed native runtime observation

Session 24958 (lease runner 12932) exited 0 after 605.49 seconds. Closure checks
confirm that the emulator/controller helper stopped, user configuration was
restored, and the retained shared lease is available. All 62 scoped loader
checks pass. The generic inherited session gate remains false because the test
ends from the host rather than through a complete game-session shutdown.

The menu-driven New Game completed all 40 stages. A verified 1280x720 native
frame, inspected only after closure, shows Jiub inside the prison ship and the
empty Name dialog with its gamepad OK hint. No name, movement, or later character
creation was automated. No fatal error, ENOMEM, or sampled RSX stall was found.

The startup bracket was 126.119562 seconds, compared with WP1412's 271.287733
seconds: an observed 53.51% reduction. Complete New Game dispatch was 127.454702
seconds versus 273.987577. These are **not a controlled speedup measurement**:
the original strict comparator rejected the pair and remains unchanged. Its
failed receipt is retained. A separately derived observational report records
`strict_comparison_passed=false` and `same_script_workload=false`.

There are five passes, 40 script runs, 12 compiles, and 276 trace records, with
no failed spans or lost/dropped records. The control had 39 runs. The precise
multiset difference is one extra `bloodmoonScript` run/target/execute in pass 1,
with its compile moved from pass 2 to pass 1. Its total execution time was
0.005869 seconds in the candidate and 0.005323 in the control. The three costly
scripts each still execute once:

| Script | WP1412 seconds | WP1413 seconds |
| --- | ---: | ---: |
| Startup | 188.156088 | 83.856659 |
| BMStartUpScript | 69.547987 | 32.572404 |
| MarkTRStartScript | 6.524440 | 2.856304 |

The retained scheduler iterates an unordered map while scripts can add scripts;
StringRefId hashes its interned string pointer. Owner Bloodmoon content starts
`bloodmoonScript` inside `BMStartUpScript`. This is consistent with the observed
order/count difference; it does not prove full quest-state equivalence. CharGen
precedes Startup in the candidate, so the split before/after entering the
interior cannot be compared as the same workload. The cache patch does not edit
the scheduler, and this observation does not justify changing script order.

The native cache reports 123,235 cell queries, 76,829 definite negatives,
411 possible matches, 45,995 builds (45,967 published and 28 abandoned),
43,928 collisions, 5,230,396 NAME observations, and zero errors. Counter
identities balance. All 622,592 payload bytes were released at scope exit.
Definite negatives avoided 62.34% of attempted static cell scans in this run;
the high replacement count leaves scope for a separately measured improvement.

Interior loadCell took 5.932914 seconds, with rendering 4.280543 and physics
1.605229. Minimum sampled kernel-free memory was 23,830,528 bytes in both runs;
that is not a total allocator/free-memory guarantee. The isolated executable's
SHA-256 is `38f80c4e39208563b011ed886bc1de26845bdf1522f6e9c547f3e48d698317d5`.
Its fixed-length isolation changes 152 strings and leaves five code sections
byte-identical. The runtime fixture changes only EBOOT among the 398 WP1410
payloads. No hardware package is created by WP1413.

## Limits

The cache assumes the already loaded ESM cell contexts remain immutable during
the synchronous startup scope. Runtime leases and already materialized cells
use the original live checks. The shared collector is for that synchronous
lookup path, not a general concurrent world-query cache.

Emulator wall intervals include diagnostic IO and nested spans overlap. They
do not establish hardware loading time, gameplay FPS, complete character
creation, or a fix for the reported physical-console freeze. The original
WP1400 physical logs already entered the prison ship before stalling; that
failure remains separate from the pre-interior emulator delay. The missing
introductory movie mapping/staging issue is also still open.

# ADR 0367: Reject PS3 inline bound-texture lists

## Status

Rejected. WP1239 remains the rolling production source baseline. No hardware update package is created.

## Context

`HandleNodeArgs` is passed by value at every recursive NIF node and contains the inherited bound-texture list. WP1246 tested a PS3-only `boost::container::small_vector<unsigned int, 4>` in place of `std::vector<unsigned int>`, with normal heap spill beyond four entries. Non-PS3 builds retain `std::vector`.

The candidate compiled with the pinned Cell toolchain. Its diagnostic recorded list elements at node entry and after property handling, entry-size bins, spill counts, and the maximum size for every model in the fixed 42-model distant-object corpus.

## Evidence

All 376 profiled node entries had zero inherited elements. Properties produced 184 elements in total, but each resulting list held at most one element. No node entered above the four-element inline capacity and no post-property list spilled. The longboat accounted for 89 nodes, zero entry elements, and 43 post-property elements with a maximum of one.

This means the measured recursive `std::vector` copies already had no elements to allocate or copy. The proposed inline storage therefore had no target work to eliminate.

The candidate's graph-conversion slice was 81,730 microseconds, 9.48% slower than WP1239's 74,652-microsecond control median. Whole OSG conversion was 136,161 microseconds and the resource chain was 267,687 microseconds, but image-manager time independently fell to 54,431 microseconds. That unrelated image variance cannot promote a graph-container change. Minimum available memory fell from the control's 18,128,896 bytes to 17,080,320 bytes, although the 12 MiB safety floor still passed.

One run is sufficient to reject this mechanism: its instrumentation proves there were no inherited-list allocation opportunities, and its first targeted observation regressed. Two additional expensive repeats cannot turn an absent optimization opportunity into a valid production win.

All correctness gates passed with zero fatal lines, 42 prebuffered models, 108 distant instances, direct save reads, compact water, and fixed-UI stereo intact.

## Decision

Reject the inline bound-texture container. Preserve the profile as evidence that inherited texture-list copying is not a useful remaining target for this corpus.

Restore the active source to WP1239 plus the WP1231 small-NIF prebuffer, with the WP1246 candidate and all timing overlays absent. Recompile the restored production translation unit.

## Hardware boundary

RPCS3 ranks code paths but does not prove physical frame-packed performance. WP1214 has no software mouse. WP1216 remains the first/current cursor-enabled hardware package and the prerequisite for resumed physical stereo validation.

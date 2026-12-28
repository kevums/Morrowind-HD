# WP-130D OSG program-permutation bridge

Status: `bounded_slice_complete`; evidence level:
`pinned_desktop_corpus_and_osg_host_object_verified`.

## Outcome

Resolved OSG world draws can now select the finite offline PS3 shader pack
without OpenGL or a runtime GLSL compiler. The mapper reconstructs the exact
desktop-trace permutation SHA-256 from a genuine `osg::Program`, including
linked helper shaders, and returns one of six tracked `ProgramId` values.

A downstream adapter enforces the boundary: known programs are forwarded with
their finite ID, while unknown or unsupported programs are reported and
skipped before any RSX-facing emit call. A downstream refusal still aborts the
render-bin extraction.

## Exact-key reconstruction

The implementation mirrors pinned OSG 3.6.5's driver-facing source assembly:

- shader list order is preserved;
- OSG built-in conversion is applied with the current State flags;
- StateSet shader defines and `#version` relocation are reproduced;
- each final source is SHA-256 hashed; and
- the compact trace JSON array is SHA-256 hashed using the exact key order.

The six supported programs exercise 14 attachments and 12 unique sources
(five vertex, five fragment, and two compute), totaling 54,306 source bytes.
All six calculated keys exactly equal the locked WP-110 desktop corpus and map
to the WP-120 finite catalog.

The generated C++ corpus fixture is cache-only and is not tracked or packaged.
The sources already remain reviewable in the tracked WP-110 JSON evidence.

## Fail-closed and lifetime rules

The mapper rejects null/empty programs, null or empty shaders, more than eight
attachments, unknown stages, unknown permutation hashes, cache exhaustion, and
sources using OSG `$DISPLAY_SETTING` substitution. The latter is absent from
the pinned corpus and is rejected because its mutable display-setting state is
not a safe persistent cache key.

Cache entries retain the `osg::Program`, preventing pointer reuse while an
entry is live. They validate shader identities, source storage and length,
source-conversion flags, and active OSG shader-define strings on lookup. OSG
has no public source-generation counter, so the eventual OpenMW hot-reload and
global-define overlay must explicitly clear this cache after mutating shader
source in place.

## Verification

- pinned OSG 3.6.5 host CTest suite: 7/7 passed;
- renderer Python suite: 13/13 passed;
- SHA-256 standard vectors: empty string, `abc`, and multi-block passed;
- exact finite-corpus mappings: 6/6 passed;
- finite-sink known-forward, unknown-skip, and downstream-abort cases passed;
- GCC 13.3.0 Release build with `-Wall -Wextra -Wpedantic -Werror` passed;
- no-assets and donor-import policies passed; and
- the clean PS3 probe cross-build passed and retained its prior exact ELF
  SHA-256, `f034572fb0c5019b6efdcfee4f6b92cb8ce65c044df282b71c961c003b57e474`.

The cache-only host test executable is 2,571,432 bytes with SHA-256
`933f47fbd64decfc207b09374af4a6b86220d5e04e4783eccf111c8e36b5d256`.

## Cache-hit microbenchmark

Three Release host runs each resolved the four-attachment `world_lit` program
262,144 times after one warm-up miss:

| Run | Cached lookup |
|---:|---:|
| 1 | 19.549 ns |
| 2 | 20.736 ns |
| 3 | 20.022 ns |

The median is `20.022 ns` per lookup on x86-64 GCC 13.3.0. This measures only
the steady-state host cache path. It is not a PPU, full-frame, or RSX timing.

## Evidence boundary

- The programs are genuine OSG objects assembled from the exact tracked
  desktop corpus, not yet captured from a complete live OpenMW cull.
- No OSG code is yet cross-compiled for PS3.
- Geometry and texture resources are not yet uploaded from `ResolvedDraw`.
- No new RPCS3 run is justified because the clean native probe ELF is
  byte-identical to the tested rolling runtime baseline.
- WP-130B v0.10 remains the current runtime package.
- No physical-hardware request is justified at this checkpoint.

## Next gate

WP-130E must translate the accepted OSG geometry and image formats into bounded
RSX residency records, bind the selected embedded program by `ProgramId`, and
emit native draw commands. Then the application overlay can install the named
world bin and capture a real Census Office cull.

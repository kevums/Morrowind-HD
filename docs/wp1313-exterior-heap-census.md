# WP1313: identify the town loading memory boundary

WP1311 V2 stops loading the fixed Seyda Neen view at 54 resident references,
with 1,795 dormant and 546 of 551 updates blocked by the 8 MiB main-memory
reserve. Its trace reports kernel availability but not free blocks already
held by libc. The renderer's RSX allocations use local video memory; their
byte counts must not be treated as main-memory consumption.

This diagnostic records `mallinfo` and the kernel memory query after successful
activation batches and the first blocked batch, at most 16 samples. It changes
no loading reserve, activation order, camera/fog distance or cache policy.
Allocator free bytes can be fragmented; `releasable` is part of `free`, not a
separate pool. These measurements alone cannot justify reducing the reserve.

The isolated build first relinks existing objects with WP1312's SDL archive
and requires the exact WP1312 raw executable hash. It then recompiles the
unchanged scene using Ninja's actual compiler arguments and requires the exact
existing object hash. Only after both controls pass does it apply the bounded
census overlay, compile a replacement scene object and link an isolated archive.
The original scene source, object, archive, executable and SDL archive are
hash-checked afterward. Existing cumulative wrappers retain the terrain, DDS
and OSG fixes and restore their authoritative inputs.

Build: `scripts/build-openmw-exterior-heap-census-wp1313.sh`.
Finalize the diagnostic EBOOT: `scripts/finalize-exterior-heap-census-wp1313.sh`.
The existing WP1311 candidate stager now accepts a nativepack directory, work
package and purpose, retaining its historical defaults and pinned WP1310 base.
Use the WP1310 bounded town runner, then `tools/analyze_exterior_heap_wp1313.py`
against its closed evidence directory. WP1312 v2.37 remains the hardware test
package; this census is not a production promotion or a performance fix.

The build passed both controls: WP1312 raw SHA
`beed9ed2f4b0a1396f6a5656fdb435e6f5bbd193ea550fec2e8115927bc649f6`
and unmodified scene object SHA
`4d86102bb0ba27eb1ab02c07f158a52ccc2c249826f8f3c42682a49be9f6e891`.
The archive audit found 369 members with only `scene.cpp.obj` changed; it
removed the verified 139 MB generated archive after retaining its identity.
All 16 authoritative file restoration checks passed. Finalization found zero
savres branches and passed all five import-table checks (585 imports).

Candidate raw SHA:
`df4696cac58551e4f90d86d8ed1734052e05ce9fd70f0a22aad1fbd3deed6943`.
Linked SHA:
`4a5dc881206b531ec730ddbdc70b7b03b1551e8160deaf79cce1b6e79bd0d887`.
EBOOT SHA:
`a1739fa5476552154e02c0692418e29cbfb7176197009dbd54f1e5627d34de22`
(18,548,656 bytes). Evidence is in
`artifacts/diagnostics/wp1313-exterior-heap-census-nativepack-v1`, with build
and finalization logs at `artifacts/wp1313-exterior-heap-census-*-v1.log`.

The analyzer's negative control uses closed WP1311 V2 evidence. It correctly
rejects the missing census while accepting the expected executable and closed,
restored runner state; see `artifacts/wp1313-heap-negative-control.json`.

## Closed runtime result

`reports/runtime/wp1313-nearby-town-rpcs3-0001` ran 319.875 seconds in the
static interpreter. The bounded runner stopped the selected RPCS3 and restored
the input record, active configuration and Default profile, removing its
temporary profile. There were zero fatal or CELL_ENOMEM lines. The generic
session-ready/finished gates remain false under this observation fixture; they
are not substituted for the scoped renderer and census checks.

All seven census checks pass in `reports/renderer/wp1313-town-heap-census.json`.
Six samples follow 19, 27, 35, 43, 51 and 54 residents. At the first blocked
batch, kernel availability is 8,298,496 bytes; the allocator owns 149,716,992
bytes, of which 149,704,400 are allocated and only 12,592 are free. Only 6,096
of those free bytes are at the releasable top. There are no mmap allocations.
This rejects the hypothesis that the guard is ignoring a large reusable heap.
The minimum later kernel availability is 8,036,352 bytes, and 570 of 575
residency updates are blocked. Final residency remains 54 with 1,795 dormant.

The unchanged WP1311 terrain checker passes all eleven gates against WP1310.
Main frames 192-207 retain seven weighted bases, 23 blends, water and sky;
they submit 135-137 draws / 30,883-31,034 triangles with zero lowering skips
and three other extractor rejections. Steady geometry uploads remain 26/frame,
and texture uploads are zero after startup. The two startup 128x128 map passes
retain 170 draws / 58,986 triangles, 143 texture uploads each, two extractor
rejections and five lowering skips each. Their defects remain unresolved.

RGB capture frame 199 / buffer 0 is byte-identical to WP1311 V2's PPM, SHA
`6dfcf89e581e0e005b692810af417d683308d979090adc922a7bf15d36a823ad`.
The decoded PNG was visually inspected and retains the scenery gaps and tutorial
popup. Depth differs from clear in 524,844 pixels; identical RGB does not prove
identical depth. The 409 staged payloads and six owner masters/archives reverify
after the run; see `post-run-payload-audit.json` in the closed evidence folder.

Do not reduce the 8 MiB reserve on the basis of this result. Next investigate
the ownership and retention of live CPU-side resources, with measured before/
after allocator use for any reclamation candidate. During residency updates,
the existing scene code clears caches only after object retirement; clearing active cache entries can
also cause duplicate resource loading, so a pressure cleanup needs an explicit
ownership contract and runtime comparison. Distant terrain stays disabled.

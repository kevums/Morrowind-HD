# WP1333 nearby resource cost census

WP1332 corrects projection but does not improve FPS. The full port's 30/60-fps
targets remain unproven. The next performance investigation distinguishes
texture capacity pressure from changing image contents in the same nearby
scene, with distant terrain and object paging still disabled.

## Measurement

`OsgNearbyRenderCensus.hpp` now prints the existing resource sink counters for
the same bounded early and later render samples. No cache limits, allocation
budgets, resource keys or eviction policy change. Texture invalidations include
capacity evictions; subtracting evictions identifies modified-image changes.
Each resource record carries frame/sample/later identity, successful upload
counts, staging bytes, resident bytes and compressed-fallback counts. The
assessor joins each record to its exact scene pass and checks the identities
and arithmetic. These are selected callback costs, not whole-run totals or
physical PS3 FPS.

## Native build

The incremental native build pins WP1332 identity
`8601a0359706409d29432008040329f8b582812bcb4b8e5014b40f7e9544e0bb`.
Only OsgNativeWorldBridge consumes the changed header. It rebuilds that object,
retains the other 31, reconstructs three verified archives and links the full
game. The two unchanged archives reproduce exactly. All 40 protected source
originals remain restored; this build does not need an engine overlay transaction.

Root: `artifacts/diagnostics/wp1333-resource-census-nativepack-v1`.

| Artifact | SHA-256 |
| --- | --- |
| Raw ELF | `02fcdedc01e3ba94fa076d412f8e7eb2fb6c404d5cc9ac9240e627e3e6c8c8f3` |
| Linked ELF | `295787dc92055e165d2ee25409c5aa47ad47b6f75ff46bba28220a47bd07f655` |
| EBOOT.BIN | `998f6a80bc2e38264ae2d6bd8a2efcfe17f6b3cd143e10c7fa066a81b3ea41cb` |

The native audit rehashes 1,983 files and verifies zero inline savres branches
and 585 imports.

## Closed game result

`reports/runtime/wp1333-resource-census-rpcs3-0001` completes in 326.166 seconds.
The resource assessor joins all 16 early and three later main-scene callbacks;
all scene/hand checks pass, including 32 nonempty hand observations. All three
later images were inspected: the first is holstered, the next two show the
dagger/hand, and buildings, moving actors, terrain, smoke and HUD remain visible.
The run preserves 410 payloads and six owner files, restores input/emulator
identities, and has no fatal or cell-memory errors. The generic menu-action
gate remains false for this direct-save fixture; closed renderer handoff is true.

| Counter across the 19 selected callbacks | Value |
| --- | ---: |
| Texture uploads | 838 |
| Texture capacity evictions | 838 |
| Modified-image changes | 0 |
| Texture bytes staged | 19,487,800 |
| Geometry uploads | 556 |
| Geometry capacity evictions | 0 |
| Vertex bytes staged | 3,722,472 |
| Compressed fallback attempts | 0 |

Texture residency stays at 127 slots in every sample. Resident texture bytes
range from 1,859,764 to 3,055,920 (about 1.8-2.9 MiB), far below the unchanged
64 MiB resource-sink/backend byte budgets. Several early passes each re-upload
110 textures and stage 2,640,544 bytes. All measured invalidations are capacity
evictions, not modified-image updates. Each of the three later samples uploads
one 15,872-byte texture, also by eviction. These observations establish slot
pressure as the cause of the sampled replacement work, not its share of total
frame time or a whole-run total.

Early submissions range from 150 to 228 and callback times from 98,038 to
222,668 us. Later submissions are 190/180/180. Final scene residency is 103 with
7,774,208 bytes available, still below the 8 MiB activation floor. No FPS gain
is established by adding these measurements. The next candidate will evaluate
255 world slots while retaining all 130 UI slots, both 64 MiB byte limits and
GPU retirement safeguards; repeat the actual scene before accepting that policy.

Reports: `wp1333-resource-assessment.json`, `wp1333-resource-routing.json` and
`wp1333-runtime-review.json` under `reports/renderer/`. Hardware remains WP1312
v2.37 for the pending timeout/reconnect test; no new hardware package is promoted.

## Shared emulator slot

At the owner's request, MAG and OpenMW now coordinate exclusive emulator use.
`invoke-shared-rpcs3.ps1` holds a shared-path OS file handle through the supplied
synchronous run and cleanup. A second writer is denied; metadata alone never
proves ownership. It refuses to launch while any RPCS3 process is already
running and never terminates another task's process or deletes its lock.

Independent processes verified that an occupied test lock rejects a contender,
and that another owner can acquire it after the first exits. No emulator was
launched for those lock tests. The real WP1333 session holds the agreed lock
through input restoration and the post-run payload audit, then yields to MAG.

# WP1398 — save-preview allocation lifetimes

The candidate removes an unnecessary overlap from PS3 thumbnail admission:
GPU readback and JPEG encoding are checked at their separate allocation phases.
The 8 MiB reserve, 1 MiB readback tile, 2 MiB encoding allowance, and image sizes
are unchanged. Native runtime validation remains pending. The full port goal is
active; the reported hardware New Game and stereo freezes remain unresolved.

## Evidence and change

WP1397 preserved all 192 explored world-map pixels through load/save/reload/save,
but its second save omitted the thumbnail. Both captures reported 11,116,544
kernel-free bytes. The first reused an existing diagnostic readback buffer and
passed the 8 MiB reserve plus 2 MiB allowance. Reload cleanup released that
1 MiB buffer. The second therefore required reserve plus 3 MiB and failed by
417,792 bytes. Aggregate capture-success flags concealed the per-save difference.

`RsxRenderDevice::captureSavePreview` already releases any tile it allocates
before returning to `StateManager::writeScreenshot`. Encoding starts afterward.
The candidate checks reserve plus 1 MiB for a new tile, or reserve alone for an
already allocated tile. After capture, StateManager queries current memory again
and checks reserve plus the existing 2 MiB encoding allowance. This accounts for
the OSG JPEG writer's image copy, codec scratch and output buffers. A rejected
encoding check clears the optional thumbnail and returns; saving can continue.

At the WP1397 observed free-memory value, a newly allocated tile leaves
10,067,968 bytes, above the reserve. After tile release, the encoding admission
margin is 630,784 bytes. These are lifetime/admission calculations, not a claim
that kernel queries reserve memory or impose hard allocator limits.

The code does not retain a diagnostic buffer, shrink the image, skip GPU fences,
alter stereo eye selection, or lower the reserve. Only the RSX capture method
and the PS3 StateManager screenshot path change. The non-PS3 preprocessed engine
tokens match after removing include directives; this is not a desktop build.

## Verification

The host harness compiles the actual retained and candidate capture and
StateManager method bodies, with the real OSG image/JPEG writer and static JPEG
library. Kernel queries, GPU transfers and screenshot dispatch are modeled.
The RGB image is already allocated at the modeled free-memory measurement,
matching the production capture query location.

The retained control rejects the exact WP1397 condition without an existing
tile. The candidate captures and encodes at that condition with and without an
existing tile, in mono and with left-eye selection. Assertions verify transfer,
fence, cache invalidation and release order, bottom-up RGB and JPEG orientation,
query boundaries and errors, allocation/map/release failures, inactive frames,
shadow passes, zero source width, memory loss before encoding, and encoding
allocation failure. Optional output is cleared on the tested rejection paths.

A 1280x720 deterministic noise surface exercises four bounded GPU bands and
produces a 518x266 JPEG of 280,104 bytes. Tracked encoding allocations peak at
1,242,562 bytes; the simple red/blue image peaks at 468,418 bytes. Tracking covers
C++ new/delete and static OSG/JPEG malloc/calloc/realloc/free requests during
encoding. It excludes shared-library internal allocations and allocator overhead,
and host sizes are not a native peak guarantee. The unchanged 2 MiB allowance is
retained. ASan/UBSan pass. The red-above-blue output was also visually inspected.

Use `artifacts/diagnostics/wp1398-save-preview-lifetime-host-v3/result.json`.
Attempt 1 exposed an incomplete allocator wrapper in the harness: nothrow new
used ASan's allocator while delete used the tracking wrapper. Matching nothrow
overloads fixed the harness without suppressing sanitizer checks. Attempt 2
passed its C++ cases but the optional Python image check lacked Pillow. Attempt
3 verifies JPEG dimensions with libjpeg and retains the noise test. Used sources
and failed-run output remain with those attempts; neither is relabeled a pass.

## Native candidate

The baseline is the audited WP1396 image used by WP1397:
`0402aa752832f0f97c42c0c5545e45b224d36a30e493a9128f2878d4f9ef335b`.
ROOT remains parked at WP1350 and is never built directly. Two retained control
objects reproduce exactly, then the two replacement objects compile against
their verified dependency sets. Thirteen temporarily substituted dependency
sources are restored. Build inputs and retained sources are unchanged.

New object hashes:

- RSX device: `1c5f204309dbe0cb34cb03becae1ec7cb125254f4b9aec55962eab8943c1a65a`
- StateManager: `6a9c941eb2b18b64cec0c9a86a724933527ef5ae4937f112b9c9a16ca046d82d`

StateManager adds only `SavePreviewMemory.hpp` to its dependency set. The RSX
dependency set is unchanged. Forty-three other retained native units stay exact.
The corrected WP1396 PNG archive remains required, with SHA-256
`06ec1563650dafc8c75553040f7f3ba673a2463aaf30759755aea4bca163a580`.
It must not be replaced with the original WP550 archive in subsequent links.

The full link passes, with 585 imports, zero inline savres branches and a
39-file restoration recheck. The independent audit verifies 5,253 hashes.
The isolated test image uses `OPENMWPS3-W1398`; 152 fixed-length string changes
leave all five executable sections unchanged and preserve the hardware wait,
GPU progress and New Game trace paths.

- Native identity: `670aa6d17c8e3af3c5fc239a0d846cce1ff10f636b36c0ca2bc3c72d88f48b13`
- Audit: `491410f0ed33cd00a0f177265162c0428bea7124eb3ebac75f34a131bafa8d88`
- Isolated EBOOT: `7ae4d55a24c498e955c043fb2420dfae0dd1c0a3daa8941ff55716ed5f1446af`

Source preparation, control reproduction, host checks, compilation, link,
independent audit and fixed-length boot-isolation tools are retained under
`tools/*save_preview_lifetime*wp1398.py` and the corresponding scripts. The two
small overlay patches are the rolling source changes. A completion seal records
the built candidate checkpoint; it does not mark the full goal complete.

## Next native test

Repeat the private interior load/save/reload/save route with the isolated
WP1398 executable. Verify each save separately: capture, the new `encode` memory
query, JPEG stored in that save, and preview display. Require a successful
capture with `existing_readback=0` after reload cleanup. At least one capture or
decode anywhere in the run is insufficient. Compare all GMAP pixels and bounds
against the original 192-explored-pixel fixture after the emulator closes.

Use the WP1394 private 5 p.m. office fixture and retain the bounded map restore.
Coordinate the shared RPCS3 lease before launching; observe only the owned
window and host receipts while live, then read guest outputs after closure.
Do not keep diagnostic buffers merely to satisfy admission. The pending
hardware engine-log question must not be repeated. Local-map presentation,
pause-menu focus/highlighting, ICU labels, native load-error handling and the
hardware New Game/stereo freezes remain open.

No RPCS3 launch or new hardware package is claimed by this checkpoint.
WP1385 v2.47 remains the latest hardware update. The unrelated WP1182 script
change and old scratch files remain untouched.

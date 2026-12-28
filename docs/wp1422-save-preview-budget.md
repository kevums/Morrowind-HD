# WP1422 — bounded Load-menu thumbnail decoding

WP1419's save contained a valid 55,099-byte JPEG, but the Load dialog rejected
decoding: 8,757,248 bytes were kernel-free, against an 8 MiB reserve plus a
1 MiB allowance. This candidate reduces the allowance to **320 KiB** after
bounding decoder scratch. It does not lower the **8 MiB reserve**.

The authoritative parent is the WP1420 native identity, SHA-256
`4419583519c68216865731d9c8724eed4e848ed3a5044e6eb4548aaa6f54febd`, shipped
unchanged in WP1421 v2.54. ROOT remains parked at WP1350; it was not built.

## Change and memory accounting

Every libjpeg allocation after creation uses a private **160 KiB arena**.
That includes JPEG header tables. Allocation exhaustion fails the optional
preview cleanly; there are no virtual arrays or backing files. The original
library manager retains and releases its small input-independent bootstrap.
The 4096-pixel dimension and 4 MiB encoded-input limits remain unchanged.

The heap-owned decoder state is released before constructing the texture
wrapper. At 259×133, RGB pixels occupy 103,341 bytes; later ARGB UI staging
occupies 137,788 bytes. The current UI bridge clears its staging vector after
each upload and stores native texture pixels in RSX memory. The decoder and
UI staging therefore do not need simultaneous allowances. Compile-time checks
cover the larger phase plus 32 KiB for bootstrap, wrappers and allocation
overhead. Kernel admission is a conservative check, not a reservation against
other threads or a measurement of allocator fragmentation.

The observed WP1419 value now passes with **40,960 bytes above the allowance
and reserve**. Actual PS3 heap peak is not established by host allocation
tracking. New `SAVE_PREVIEW_BUDGET` records expose workspace size, arena high
water, exhaustion and decode outcome for native validation.

## Verification

- The real JPEG decoder reproduces all eight positive reference outputs
  byte-for-byte, including the exact WP1419 save image. Existing crop,
  orientation, grayscale, tiny, HD, 4096-square, corruption, truncation,
  unsupported-format and admission tests pass under ASan/UBSan.
- Zero arena, one byte below the measured arena requirement and state
  allocation failure reject cleanly; subsequent decoding succeeds. All
  tracked decoder allocations are freed on the tested paths.
- Host workspace is 177,376 bytes; tracked decoder heap requests peak at
  179,487 bytes. The actual WP1419 JPEG uses 19,616 arena bytes. Host sizes
  are not native guarantees, and shared-library/internal allocator overhead
  is not counted.
- The actual Load-dialog body rejects the observed memory value in the
  retained control and publishes the image in the candidate. Exact threshold,
  one-byte-below, failed kernel query, empty/corrupt image and allocation
  failure/recovery checks preserve the selected save. Kernel and OSG objects
  are modeled in this dialog harness.
- Native headers compile against the shipped JPEG 8 ABI. Disassembly records
  its input-independent bootstrap requests of 168, 264 and 48 bytes, in
  addition to the library's small-pool slop and heap overhead.
- The unchanged non-PS3 preprocessed dialog tokens match; this is not a
  desktop build.

Accepted evidence is `wp1422-save-preview-budget-host-v3` and
`wp1422-save-preview-budget-edges-v3` under `artifacts/diagnostics`.
Host v1 found missing row padding: optimized host JPEG code wrote beyond its
requested row width. Source v2 pads rows and allocation extents to 32 bytes,
following the [upstream memory-manager contract](https://github.com/libjpeg-turbo/libjpeg-turbo/blob/2.1.5.1/jmemmgr.c).
The failed source/run is retained. Its originally published overlay is saved
as `wp1422-save-preview-budget-source-v1/rejected.patch`; the rolling overlay
now matches accepted source v3. Edges v1 passed the dialog tests but rejected an
incorrect expected native bootstrap size of 40; actual disassembly shows 48.
Neither failed attempt is relabeled a pass. The first native observation
displayed the thumbnail but failed its diagnostic check: PS3 printf does not
support `%zu`. Source v3 uses `%llu` with explicit `unsigned long long` casts.
The allocator is unchanged from source v2, and the complete host/native
verification is repeated against source v3.

## Native build

The dependency census selects exactly one linked consumer, `savegamedialog`.
Its retained control reproduces exactly. The candidate changes the dialog
and decoder header and adds the arena header; all other dependencies match.
All temporarily substituted sources are restored. The other **51 objects**
remain unchanged.

The complete parent raw ELF reproduces exactly before linking the candidate.
All four ordered archive payload sets are checked, including duplicate member
names. The final image has 585 imports, zero inline savres branches and the
39-file restoration recheck passes. Linked text grows 2,192 bytes and data
88 bytes; BSS is unchanged. Scratch remains temporary heap storage.

- Native identity: `28d9094ad395ed3279220377922ef98a6e9923bc420c24e9ba0434d48e0274aa`.
- Isolated EBOOT: `a989beca111ea1c08f17256954cf60fe6eb74bac765a1340c249b902a5e19562`.
- Isolated ELF: `3e6b2255349be3c6f35366ac7f2528a1b424c6bea754060cd2f8f6d917299e34`.
- Profile: `OPENMWPS3-W1422`. All five executable sections stay unchanged
  during the 152 fixed-length runtime-path substitutions.
- Audit: `reports/renderer/wp1422-save-preview-budget-link-audit-v2.json`.

## Closed RPCS3 observation

The corrected candidate passes **56/56 scoped checks** in 282.72 seconds.
The original WP1419 character loads through the normal Load menu. Its
thumbnail is visible both on the title screen and after loading Seyda Neen.
Cancelling Load and the pause menu returns to the world with HUD restored.
The native 1280×720 capture is independently checked against its recorded
pixel hash and its lossless PNG was visually inspected after emulator exit.

Native diagnostics report a **177,688-byte workspace**, **26,560-byte arena
high water**, no exhaustion and successful decoding on both visits. Kernel
free memory is 44,277,760 and 12,820,480 bytes. This run does **not** reproduce
WP1419's lower 8,757,248-byte value; that boundary is covered by the actual
dialog harness with a modeled kernel query, not by an emulator comparison.

All three masters and archives load; the 399 staged payloads, six owner
content files and original save are preserved. Emulator settings and input
profiles are restored. Both observation sessions, helpers and emulator
processes are closed; the shared lease is available and its lock retained.
The first run remains failed (55/56) for the unsupported diagnostic format.
Its capture still shows the thumbnail. Neither run creates a new save.
The separate Time Played formatting issue remains visible.

Evidence: `reports/renderer/wp1422-save-preview-review-v2.json` and
`reports/renderer/wp1422-save-preview-acceptance-v1.json`. Run 1 is retained
alongside run 2 under `reports/runtime/wp1422-save-preview-*`.

## Reproduction and scope

Use the retained source manifest and isolated pipeline; never build the
parked root. In a fresh evidence namespace, prepare source v3, then run
`scripts/build-save-preview-budget-v2-wp1422.sh` under WSL. The corrected
runtime fixture is prepared by `tools/prepare_save_preview_budget_runtime_v2_wp1422.py`
and launched by `scripts/invoke-save-preview-budget-v2-wp1422.ps1` on Windows.
These tools intentionally reject existing evidence destinations. The exact
eight controller commands and closure receipts are retained with each run.

This observation covers ordinary loading and thumbnail display, not walking,
new saves, New Game, stereo, Move, full gameplay or performance acceptance.
WP1421 v2.54 remains the latest delivered hardware update. Physical New Game
and stereo freeze resolution, full port completion and hardware FPS remain
unverified.

# WP1396 — restore explored maps with bounded memory

WP1395 identified an explored-map loss after a low-memory reload. WP1396 replaces
that silent skip with restoration into the existing map image. The actual saved
954×864 map now restores exactly in host tests at the modeled 8,101,888-byte
kernel-free reading that triggered the original failure. Native runtime evidence
is still pending. Hardware New Game and stereo freezes remain unresolved; the
latest hardware update remains WP1385 v2.47.

## Map restoration

MapWindow always calls GlobalMap's restore method and adds visited markers only
after it succeeds. For matching bounds and dimensions, the PS3 path decodes into
the existing bottom-up RGBA image, then marks it dirty and binds it to the overlay
texture. It cancels queued publication from the previous image before restoring.

The decoder uses one fixed allocation: a 256 KiB arena plus state (262,448 bytes
in the host harness). All libpng/zlib allocations and a validation scanline come
from that arena. The real saved map peaks at 61,488 arena bytes with libpng 1.4.4.
It does not allocate another 3,297,024-byte image or a height-sized row-pointer
array. The first decode validates all rows and CRCs without changing the output;
the second reads the same immutable input into the existing pixels. Adam7,
palette, grayscale, RGB/RGBA, transparency and gamma conversion are supported.

Changed content bounds or pixel resolution retain the previous decode/resampling
path. The existing 8 MiB reserve still applies to that allocation. If it cannot
be admitted, the load fails explicitly rather than silently turning a subsequent
save into an unexplored map. The StateManager error path returns to the menu and
reports a load error; the original save file is not overwritten. Corrupt or
unsupported image data also fails the load. This is not complete low-memory
support for changed map bounds or Tamriel Rebuilt.

The two-pass decode trades extra PNG decoding time for bounded storage and
validation before publication. Its native load latency and interactions with
actual rendering have not been measured. A failed second pass must abort loading;
the API does not promise rollback of partially written output after an unexpected
second-pass failure. No partial image is intentionally published on error.

## PS3 codec compatibility

The host initially used libpng 1.6.43. Repeating the tests against the PS3's actual
libpng 1.4.4 exposed two problems that those first tests did not reveal:

* Its 16-bit strip/gamma path changed some identity RGB samples by one level.
  The map helper now keeps full-precision gamma conversion and normalizes the
  resulting samples in a row callback. Both codec versions pass the same corpus.
* Its chunk-error formatter copied 64 bytes from a short error string. ASan
  caught an overread while reporting a corrupt CRC, before the error callback.
  A narrow vendor overlay bounds the copy by both the terminating zero and the
  existing 63-character message limit. The native formatter control reproduces
  exactly; only that member changes in the linked PNG archive. Its other 14
  members are retained. Vendor source is not edited in place.

The second fix is included in the PS3 candidate link as well as the host codec
tests. Passing tests against a patched host codec alone would not validate a
candidate still linked with the original archive.

## Verification and retained evidence

The harness uses real OSG image storage and PNG readers/writers, extracting the
actual GlobalMap::read and MapWindow::readRecord bodies from retained control
and candidate sources. Kernel-memory reporting, GUI environment and publication
scheduling are modeled. It verifies the old blank-map behavior, exact candidate
pixel restoration, texture binding, marker ordering, corrupt-image rejection,
low-memory changed-bounds rejection and high-memory legacy resampling. Desktop
preprocessed tokens remain unchanged; this is not a desktop game build.

ASan/UBSan pass with libpng 1.6.43 and 1.4.4. Fourteen format/conversion cases and
twelve rejected-with-output-unchanged cases pass, alongside invalid destination
and input-alias checks. The actual interior save fixture preserves all explored
pixels. These are host results, not a new native saved-game round trip.

The current inputs are:

| Evidence | Location under artifacts/diagnostics |
| --- | --- |
| Reproduced engine controls | wp1396-map-restore-control-v1 |
| Current source and helper | wp1396-map-restore-source-v3 |
| libpng 1.6 host result | wp1396-map-restore-host-v5/result.json |
| libpng 1.4 host result | wp1396-map-restore-png14-host-v4/result.json |
| Corrected native PNG archive | wp1396-png-error-native-v2/result.json |
| Current engine objects | wp1396-map-restore-native-objects-v2/compiler-result.json |

The current source helper and both overlays are versioned in the repository.
Earlier source, object and test attempts are retained with their used source/tool
copies. In particular, native-objects-v1 uses the superseded 16-bit conversion and
must not be linked. PNG14 host-v3 preserves the sanitizer report of the vendor
overread. Earlier host attempts include compiler failures and an OSG interlace
warning; their results were not relabeled as passing. The current tests compare
Adam7 output with a noninterlaced reference containing identical pixels to avoid
the old OSG reader's own interlace handling limitation.

Native compilation reproduces both retained control objects before replacing
GlobalMap and MapWindow. The other 43 substituted engine units are retained.
The link reconstructs the three previous engine archives and separately selects
the corrected PNG archive. ROOT remains parked WP1350 and is never built directly.
All temporary source substitutions are restored.

The native audit passes with 5,195 input hashes verified, 585 imports, zero inline
save/restore branches and a 39-file restoration check. It independently verifies
both changed engine objects and the single changed PNG archive member. The report
is `reports/renderer/wp1396-map-restore-native-audit-v1.json`, SHA-256
`11c94a3d66508b474350ce8544b0636224856b6b07a88a820383661b5cd84489`.
The native identity is
`0402aa752832f0f97c42c0c5545e45b224d36a30e493a9128f2878d4f9ef335b`.
The unisolated EBOOT is 18,638,976 bytes, SHA-256
`efd9f4d586b7917d26ea756ee3a82838420d60534ad008ff4e40cbb14d263569`.

The isolated executable is under
`artifacts/diagnostics/wp1396-map-restore-isolated-nativepack-v1`. Independent
reconstruction confirms the established 152 string replacements and five
unchanged executable sections; 585 imports remain valid. It uses a fresh WP1396
profile and preserves the wait, GPU-progress and New Game traces. Its EBOOT hash
is `65f89e8f96fc4fb443e81514206ca7d5cf31476bc3db66b1ed8e8b0978a6227b`.
No emulator was launched and no shared lease was acquired in this work package.
The completion seal records a candidate checkpoint, not completion of the port.

## Next runtime check

Use the private WP1394 5 p.m. interior save, which still has 192 explored pixels;
the later 6 p.m. save is already blank. Load, save, reload and save again, comparing
the resulting GMAP pixels after the emulator closes. Observe map display, journal,
ordinary gameplay, menu responsiveness and load-error handling. Preserve owner
saves, the existing fog and nearby geometry settings. Screenshot admission and
the hardware New Game/stereo failures remain separate open checks. Do not repeat
the already pending hardware engine-log question.

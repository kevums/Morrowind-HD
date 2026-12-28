# WP1392 — retained-source save-preview build

WP1391 supplied bounded screenshot capture and JPEG decoding plus sanitizer tests.
WP1392 checks those changes in the retained native game, starting from the audited
WP1388 image. This work does not establish physical PS3 New Game or stereo success.
The installed hardware update remains WP1385 v2.47.

## Source corrections found before linking

The parked ROOT is WP1350 and must not be built directly. WP1391 accidentally
derived `RsxRenderDevice.hpp` from that parked header. The current binary instead
uses the WP1367 header, which includes map and inventory-preview interfaces and
storage. WP1392 rebases only the new private capture/readback declarations onto
that retained header. No member data or virtual interface is changed.

The first control build reproduced GameShellBootstrap, LegacyGlRsxCommandSink,
RsxRenderDevice, ScreenshotManager and StateManager byte for byte. SaveGameDialog
did not reproduce: its parked source contains a load-dispatch diagnostic absent
from the shipped object. The WP1330 production snapshot removes that diagnostic.
The corrected source manifest uses that snapshot. SaveGameDialog was already
built into the original archive using this source; it simply was not among the
44 subsequently substituted objects. Archive membership alone cannot establish
which parked source produced an object.

The unsuccessful objects and report remain in
`artifacts/diagnostics/wp1392-save-preview-native-objects-v1`. They were never
linked; the report confirms all overlaid sources were restored. The corresponding
source-v1 manifest and snapshots are retained. Source-v2 contains the corrected
candidate. Its capture and preview-decoding bodies are identical to the WP1391
host-tested bodies; the additional Load-dialog difference is outside that section.

## Verification scope

Native compilation passed in `wp1392-save-preview-native-objects-v2`: six exact
controls and six candidate objects. RsxRenderDevice, ScreenshotManager,
StateManager and SaveGameDialog changed. GameShellBootstrap and
LegacyGlRsxCommandSink remained byte-identical. Candidate dependencies added only
the preview helpers and required SDK headers; none were removed. Shared sources
and watched build inputs were unchanged after restoration.

The native compiler verifies all six linked consumers, including the three
recorded consumers of the RSX header. Three standalone probe targets are explicitly
excluded. Each control must reproduce the retained object before any candidate is
compiled. Compiler-generated dependency lists and input hashes are compared with a
preprocessing pass; all temporary source overlays are restored in a `finally` block.

The full link and SELF creation passed. All 585 imports pass the ELF import audit,
there are no inline save/restore branches, and the 39-file restoration gate passes.
Native identity: `f0feb27425e1d3d05ed01bcf1c2ce245e6ad9d0b0c3d93e743d4c18c07e5c5ad`.
Unisolated EBOOT: `bcbe6759bfe3ab1629d86015883fad130d0f4730ae21ed4ae387cde210944f3a`
(18,635,120 bytes). These build checks are separate from the pending runtime test.
The independent native audit passed after rehashing 4,956 files; its record is
`reports/renderer/wp1392-save-preview-native-audit-v1.json`.

The runtime image uses the fresh `OPENMWPS3-W1392` profile and private probe
namespace. Boot isolation changes 152 fixed-length strings, preserves all five
executable sections, and retains the existing wait/New Game/GPU progress traces.
The isolated EBOOT is
`artifacts/diagnostics/wp1392-save-preview-isolated-nativepack-v1/EBOOT.BIN`, SHA-256
`9da100095f3428ba6acf8fe1283adcf66660132ab37c958c3749af26668bf23d`.
It has not been launched or packaged as a hardware update.

The linker reconstructs all three retained archives from their original members
and the 44 prior substitutions, requires their exact previous hashes, then applies
the six candidate objects. The resulting set has 45 substitutions, with 39 retained
unchanged. Both the scene-clear context and screenshot callback binding must resolve
to one shared symbol across the engine and RSX code. The independent audit also
checks dependencies, source transformations, final imports and restoration.

Runtime validation must use a private copy of the WP1390 save with its old
1280×658 black JPEG. First establish that opening Load stays responsive, whether
the preview is admitted or omitted. Then load, make a fresh ordinary save, reload,
and check nearby scenery and the journal. Where capture is admitted, verify a
518×266 screenshot and a correctly oriented 259×133 displayed preview. The
existing GPU fence remains unbounded; successful compilation cannot prove DMA
completion, save-preview pixels, hardware stereo or frame rate.

No world visibility, fog, distant-terrain policy, memory reserve, owner content or
save data is changed by this build. Old failure evidence stays intact.

# WP1403: composition constant ordering candidate

WP1403 moves the shared composition LOD-zero write from texture selection to
`bindCompositionPipeline`, immediately before fragment-program binding. A paired
composition now writes that constant once instead of once per eye. Texture
selection, eye geometry, viewport/scissor, flip cadence, waits, allocations and
shader binaries are unchanged. The candidate is now linked into a complete,
audited PS3 executable; WP1402 v2.49 remains the delivered hardware diagnostic.

## Evidence and limits

The WP1402 native identity retains the WP1398 renderer source, SHA-256
`54fa9fffc75be51694a5aec682d86092d772cee4c9840a59ad37b09ffaaa1330`.
Its composition pipeline binds the fragment program, then `bindTexture` queues
a constant write before each draw. The linked SDK's setter calls its inline
transfer routine and does not rebind the fragment program. The pinned SDK
[sample](https://github.com/ps3dev/PSL1GHT/blob/e965e3d895e13f4d6118e14556e7791967060ce6/samples/graphics/rsxtest/source/main.cpp#L484)
writes constants before binding; its
[command implementation](https://github.com/ps3dev/PSL1GHT/blob/e965e3d895e13f4d6118e14556e7791967060ce6/ppu/librsx/commands_impl.h#L847)
separates transfers from fragment-address commands.

The audit resolves `-lrsx` using the retained link command's search order and
checks the installed archive, SHA-256
`fcfd78d050012252633c6aee4752bede5a8cca4d776ed1e22c7e56909cb252ea`.
It records disassembly of the setter, inline transfer, load and update routines,
and checks the relevant local SDK source against commit
`e965e3d895e13f4d6118e14556e7791967060ce6`.

This supports aligning composition with the SDK's ordering. It does **not**
establish why the physical PS3 first flip stalls. The previously received
sequential logs stop at a flip wait before the second eye; they do not contain
the later GPU progress labels needed to localize that stall. The existing flip
queue order matches the SDK guidance and was left unchanged.

ADR 0124/WP932 previously demonstrated constant-delivery problems in the world
shader and repaired them with epoch-owned CPU patching. WP1403 does not replace
that path or claim to certify arbitrary SDK constant values. Its host test models
binding visibility and records calls; it does not execute GPU transfers, shader
pixels, caches, HDMI output or physical stereoscopy.

## Validation

- Actual retained and candidate composition/texture/quad method bodies run in
  an ASan/UBSan host recorder: 16 cases each, including one/two eyes, color/depth,
  720/1080 target sizes, repeated binds and a preceding nonzero LOD. The retained
  variant exposes 48 modeled ordering violations; the candidate exposes zero.
- The original native renderer object reproduces byte-for-byte before the
  candidate compile. The candidate compiles with the retained toolchain and
  unchanged dependency set; one of 45 selected objects changes and 44 are retained.
- Source restoration, checked-input hashes, tool derivation and SDK evidence
  pass the 667-file review. Native compile session 37889/runner 6760 exited zero,
  and the shared lease was independently available afterward. No emulator or
  Computer Use session was launched.

Candidate object SHA-256:
`6b9e904f70bf2d28effcd8668f5073df53ae8a4decf2e56f9c43c20af3fce6de`.

Review: `reports/renderer/wp1403-composition-order-review-v1.json`.
Sources: `artifacts/diagnostics/wp1403-composition-order-source-v1`.
Object/control: `artifacts/diagnostics/wp1403-composition-order-native-objects-v1`
and `artifacts/diagnostics/wp1403-composition-order-control-v1`.
SDK excerpts/disassembly: `artifacts/diagnostics/wp1403-composition-order-review-v1`.

## Full executable

The full link retains the WP1402 scene object and its first-interior diagnostics.
All three replacement archives reproduce their retained controls before the
renderer object is substituted. The full native audit passes 5,396 files,
585 imports and restoration of all 39 protected inputs. The inherited inline
save/restore branch check reports zero offending branches.

Boot isolation reconstructs 152 fixed-length string edits and preserves all five
executable sections. It selects the private `OPENMWPS3-W1403` profile. The
existing w1372 RSX wait, w1374 GPU progress, w1375 New Game and **w1402 cell-load**
trace filenames remain present; the cell trace was not renamed to w1403.

Isolated executable:
`artifacts/diagnostics/wp1403-composition-order-isolated-nativepack-v1/EBOOT.BIN`,
18,641,744 bytes, SHA-256
`036bf3529897c5a80e8e5d9525b686a2b528df8d084a9929bc14f98b2f5fcf66`.

- Native identity: `96bfe8e4530272f7d34af4f8d421d71e1bf3a072cd16302e4a2748ca9aeed4dc`.
- Native audit: `7aa14ddf412e6c075e176406345bcb5b7abeeb78f6e19f74972066c3a131e862`.
- Completion seal: `c58fbd2ed337badfea386623fca2942f55000e5e742013cc35e562b302957037`.

See `reports/renderer/wp1403-composition-order-native-audit-v1.json`,
`reports/renderer/wp1403-composition-order-isolation-v1.json` and
`reports/input/wp1403-native-completion-seal-v1.json`. The seal reconstructs all
six link/isolation tool derivations and records the final artifact hashes. It
references the completed dependency audit rather than repeating its full scan.
The earlier object-review report remains an unchanged record of the pre-link
checkpoint, where `game_linked` was false.

Native link session 77379/runner 41204 exited zero. Its independent closure
confirms the runner stopped, RPCS3 is absent and the shared lease is available;
the lock file remains. The script removed its temporary reconstructed archives
after linking. No emulator launch or UI interaction occurred in this build.

## Continuation

Keep ROOT parked at WP1350. This candidate has not been packaged or accepted in
RPCS3/physical hardware. Preserve WP1402 as the single current user
test target so the New Game trace remains attributable. When its result arrives,
use the last object/phase and memory records to localize the ship-loading hang.
The WP1400 logs are already received; do not request them again.

The next stereo runtime check can use the completed isolated executable. Verify
first-flip progress and visible saved-world composition before any hardware
promotion. The corrected PNG archive, New Game diagnostics, controller reconnect
and current menu/map/save behavior are retained. Keep runtime and physical stereo
acceptance false until separately observed. Respect the earlier Computer Use
stop; the full goal is active again, but this build has not resumed that stopped
UI test.

# Native color-write masks

The native renderer previously discarded `osg::ColorMask`. OpenMW's first-person
callback uses disabled RGBA writes for its opaque-depth traversal, so carrying
that state is required before implementing the callback's separate targets.
WP1325 adds this prerequisite. It does not enable the first-person callback.

## Implementation

The extractor resolves the live inherited color mask once per geometry, including
OVERRIDE and PROTECTED behavior. The resource sink carries the four channel bits
into `NativeDrawPacket`. Each UI, world, terrain, sky and shadow submission writes
the RSX mask explicitly, including restoration to all channels. Stereo UI maps
the same channels into MRT1. Invalid masks are rejected before submission.
The existing diagnostic sky alpha clear respects the alpha-write bit.

Draw fingerprints now include the mask. A legitimate depth-only pass can therefore
be distinguished from an otherwise identical color pass.

Capture schema 2 uses the packet's first previously reserved byte for the mask.
Header and record sizes are unchanged. The reader accepts schema 1 with its old
zero-reserved-byte requirement and all-channel behavior; schema 2 accepts masks
0-15 and still requires the remaining reserved byte to be zero. The actual fixture
writer and shadow-pair analyzer follow that contract. A mask change is not an
allowed matrix-only difference between shadow captures.

## Validation

Host exec 3337 passed the full extraction/resource pipeline and existing leaf,
terrain, shader mapper, particle, fog and resource-lifetime regressions with
Werror. All 16 masks, inherited override/protection, restoration, and unchanged
depth/alpha/material/matrices pass. Replay checks cover all masks, schema 1 and
three malformed records with resource cleanup.

Control exec 99809 passed actual writer/reader round trips for all 16 masks. The
old extractor from `84c094d1`, recompiled against the current packet layout, fails
at exactly the missing-mask assertion. An initial control fixture failed because
it omitted the writer's existing three-shadow contract; only the test setup was
corrected. The original failure is retained as exec 97128 / controls-v1.

The reproducible Python shadow-format check passes seven valid/invalid cases
against bytes emitted by that actual writer:

```powershell
python tests/renderer/test_shadow_capture_color_mask_wp1325.py `
  artifacts/diagnostics/wp1325-color-mask-controls-v2/actual-color-masks.omwps3lw `
  <new-output-directory>
```

Native exec 39754 recompiled all 14 affected consumers and reused two verified
WP1324 objects. Dependency preflights and the original ordered link inputs pass.
Finalizer 28904 passed all 39 protected original inputs, zero savres branches,
and five import checks covering 585 imports. Native artifacts are retained in
`artifacts/diagnostics/wp1325-color-mask-nativepack-v1`:

| Artifact | SHA-256 |
| --- | --- |
| Raw ELF | `b1bc17f06244fc06642390fbd79c0f388c75b49163514d2078cddbda134c6b22` |
| Linked ELF | `cce71fba0e6bffb613f9798912277aba7f913235e0a76ffc3ecc00db66d7c0e4` |
| EBOOT.BIN | `ee5cd0b8d4e63c6a5d4194ff8a4e2f3ef7e05b92f03ff6e2f4c56a234a1f24c5` |

Runtime exec 20771 completed after 323.124 seconds. RPCS3 is stopped, all four
config/input identities restored, and all 410 payloads plus six shared owner
files pass their audit. No fatal or CELL_ENOMEM lines occur. The generic nested
menu runner's inapplicable false gate is retained; the street collection and
render checks are assessed separately.

The same fixed camera, 720p mono/balanced settings, 4,096-unit far plane and disabled
distant terrain/object paging pass the eight common comparison gates. The original
16-frame census (176-191) and eighth-frame image (183) retain seven original render
gates plus the explicit WP1323 rejection-to-submission transition at 189-191.
The raw historical rejection-count failure is retained. Particle (8), additive-fog
(11) and untextured (6) checks pass. Three later image/native-pass joins pass:

| Frame | Native draws | Triangles | Weighted terrain / later layers | Particle draws |
| --- | --- | --- | --- | --- |
| 223 | 139 | 31,789 | 10 / 29 | 2 |
| 287 | 139 | 31,789 | 10 / 29 | 2 |
| 383 | 191 | 38,454 | 10 / 29 | 2 |

All later passes retain water and sky, with zero lowering skips and one repeated
fingerprint each. Rejection reasons 2 and 6 remain one each; their detailed late
identities were not recaptured. All four images were viewed. The right facade,
roof, chimney and smoke remain visible in every later image; the left facade,
terrain, moving actors, sky and HUD also remain visible.

Surrounding residency records show 88 at all later captures. The final update
also reports 88 residents after 549 updates, with no actor retirement or global
cache clear. The original control ends at 108 after a retirement/cache clear;
WP1324 had another retirement. These final states do not isolate a performance
change. Loading remains memory-blocked and incomplete. Reused assessment tools
retain their original WP identifiers inside some WP1325-named reports.

## Remaining first-person work

Actual RSX pixel behavior for non-all masks is not yet established by the town
fixture. The first-person callback still needs explicit target routing, a separate
first-person depth surface, an opaque-depth producer before transparency, and
failure-safe state/target restoration. Its two required traversals must retain
source alpha/depth semantics and the actual culled matrices, including stereo.
See [the source contract](wp1316-first-person-render-contract.md).

Hardware package remains WP1312 v2.37. This checkpoint makes no physical PS3
performance, complete nearby-rendering, or first-person acceptance claim.

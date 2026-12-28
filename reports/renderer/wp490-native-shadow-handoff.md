# WP-490 production native-shadow handoff certificate

Status: the production OpenMW shadow state is connected to the bounded RSX
producer/consumer frame graph; the exact schema-12 package passes RPCS3; the
complete shell links and packages; RPCS3 still stops before OpenMW `main`

## Production handoff

`MWShadowTechnique::prepareStateSetForRenderingShadow` now publishes the
authoritative per-view values that could not be reconstructed safely in the
draw callback: all three late `shadowSpaceMatrix` values, exact `Texture2D`
identities and source units, cascade indices, texture sizes, and shadow-camera
projections.

The handoff retains four bounded publications. Reusing a traversal number
creates another slot, which preserves sequential stereo cull visitors. A
shadow draw selects a cascade only by a finite, unambiguous projection match.
A perspective draw receives missing late matrices only when all three of its
exact texture identities select the same publication.

`RsxRenderDevice` implements the new `NativeWorldFrameGraph` contract. It owns
the fixed 256-by-256 cascade targets, neutral white clears, surface changes,
producer begin/end, exact frame-texture registration, and restoration of the
main surface. The OSG layer never receives an RSX offset or resource handle.
A producer is published only after a complete extraction with at least one
submitted caster; missing or discarded slots are registered as white far-plane
targets before the perspective consumer.

## Host and Cell gates

All 18 configured host tests pass. All 89 renderer evidence tests pass with the
bundled Python runtime. These include repeated traversal-number publications,
exact wrapper texture identity and size, three consumer ensures, and incomplete
state rejection.

The patched OpenMW shadow technique and new handoff translation unit compile
with GCC 13.2.0 PPU. The complete OpenMW target links, and its symbol table
contains both the OpenMW publication functions and the RSX begin/ensure
implementations. The debug executable is 1,080,595,664 bytes with SHA-256
`76221feef2486be4d807bf1ac23e1ad16903f4797407b57345ff54fcf7e12773`.

## Exact RPCS3 probe

RPCS3 `0.0.42-19745-2dc6cf01` completes schema 12 with zero guest failures.
The decisive result is:

```text
OPENMW_PS3_SHADOW_CASCADE_RESULT passed=1 targets=1 frame_textures=1 frame_graph=1 neutral=1 shader=1 alpha=1 distinct_depth=1 size=256x256 passes=3 draws=3 rejected=0 registrations=6 offsets=0x0edb0480,0x0ed30380,0x0ecb0280 transparent=0xffffffff,0xffffffff,0xffffffff opaque=0xff333333,0xff808080,0xffcccccc hashes=0xb0dd7687cf7ccf03,0x09a7d1ab279b2e83,0x0c0a183da10a512b
```

The first frame renders three distinct alpha-cutout depth maps through the
production frame-graph API and resolves all three exact consumer requests. A
fresh frame then registers and reads back all three missing targets as neutral
white. The existing native world and native UI probes also pass.

## Rolling updates

Both payloads contain exactly `PARAM.SFO` and `USRDIR/EBOOT.BIN`.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| v0.64 probe EBOOT | 222,320 | `212674dccbfffa25006cc8e6e3199b8db8c2017c9cf96a2ccf85ce57fb86144b` |
| v0.64 finalized package | 223,920 | `129f4b9093819692e4c9a356af2e135b8b8641d6c86951e834cff074f7141e8f` |
| v0.65 stripped/sprxlinked ELF | 61,219,000 | `f0e11e3a09ce711d1186e324284b7d046091eec9b14e6811797f3cb89e98357c` |
| v0.65 game-shell EBOOT | 19,988,336 | `b5939740287fc7914fe804f61d549c95576c67f704697515d28cd609a922f860` |
| v0.65 finalized package | 19,989,936 | `86e6f553d16487380e732818d9c802d65f9f5c350b140c195dd84136fd7a5b2c` |

## Complete-shell RPCS3 boundary

The exact v0.65 SELF completed a 1,801.306-second cold-cache run. A warm run
reads the OPD at 2.523 seconds, reaches `cellProcessElf` at 22.114 seconds, and
reaches the repeatable `_sysProcessElf` HLE TODO at 22.169 seconds. It emits no
fatal lines, creates no native-frame marker, and leaves RPCS3 configuration
SHA-256 `7efdfb666f5d52103b7913a9a0d949fd37cffaff88661642431af229e09aed24`
unchanged.

This is the established RPCS3 loader limitation before OpenMW `main`, not a
production-shadow failure. Accordingly, WP-490 proves the implemented and
linked production contract plus the real RSX frame-graph probe. It does not
claim a complete-shell gameplay frame, an observed outdoor shadow, shadow
quality or performance, frame-packed stereo gameplay, or physical-console
execution.

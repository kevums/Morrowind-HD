# WP-130A real-NIF scene gate

## Outcome

Proceed with the direct render-record route, with constraints. A real Morrowind
`furn_de_chair_01.nif` now passes from a pinned host decoder through resolved
shape records, the certified `world_lit` program, and the native RSX device. The
final RPCS3 image contains the complete textured chair and passes every
quantitative comparison threshold.

This is the one-NIF half of WP-130. It is not yet the promised lit interior or a
live OpenMW/OSG render-leaf bridge, so the broader work package remains open as
WP-130B.

## Content and provenance boundary

The input came from the user's `Morrowind.bsa` (SHA-256
`3dcd5e6bfa08245521a53374bf733ee5c920df49103898a15aa31144ad64cf48`).
The 16,269-byte NIF has SHA-256
`fb684a6b9f0e4e7dcf4cdc54eb8753e3582ad0f6ea4ff458be10c4653c0a7529`
and identifies as NetImmerse 4.0.0.2. OpenMW 0.51.0 `niftest` accepted the
archive resource with exit code zero.

The host exporter pins `nifly` commit
`134124c2b6e6e369897abb3dc62e16e74629014e` and keeps that GPLv3 dependency
outside the PS3 runtime. It found five shapes, retained four static textured
shapes (247 vertices and 272 triangles), and excluded one collision shape. All
four retained shapes resolve to depth test/write with `LEQUAL`, texture apply
mode 2, and no alpha test.

No NIF, texture, converted header, or image is tracked. A completely fresh PS3
build without the cache fixture succeeded; its ELF contains none of the chair
name, source hash, or texture names. The fixture-bearing test package is marked
nonredistributable because it embeds converted user-owned game data.

## Direct records and Project Atlas batching

The four resolved NIF shapes produce four logical direct records with matching
extraction and replay hash `0x4554cebc5d32a853`. Compatible records are then
lowered into one physical indexed RSX batch. Project Atlas-style preprocessing
expands repeated UV tiles into a 912x386 one-pixel-gutter atlas and remaps the
vertices, so the physical draw can clamp safely without changing the visible
repeat pattern.

| Measure | Result |
|---|---:|
| Logical records / physical RSX batches | 4 / 1 |
| Vertices / indices / triangles | 247 / 816 / 272 |
| Vertex / index / texture bytes | 12,844 / 1,632 / 1,408,128 |
| Total runtime fixture payload | 1,422,604 bytes |
| 4,096 record extractions | 1,305 us (0.319 us/scene) |
| 4,096 record replays | 757 us (0.185 us/scene) |

Those timings are translated PPU measurements under RPCS3 for already-resolved
shape data. They exclude host conversion, OSG traversal, RSX execution, and
physical-console time.

During development, RPCS3 rendered the first shape but later per-shape
submissions appeared black. Depth modes, polygon offset, shared texture and
material state, index addressing, waits, and texture invalidation did not alter
the symptom. The repeat-aware atlas and single compatible batch removed it and
also match the intended PS3 draw-call-reduction strategy. This is an RPCS3
observation, not evidence of a hardware defect.

## Image and runtime evidence

Pinned RPCS3 `0.0.42-19745-2dc6cf01` completed the schema-8 gate at 1280x720
with zero guest failures. It reported four logical draws, one RSX batch, 188 of
2,304 grid samples non-clear, and full-frame hash `0x543af1406695a4e7`.

| Image check | Result | Required |
|---|---:|---:|
| Silhouette IoU | 0.9231 | >= 0.90 |
| Bounding-box maximum delta | 1 px | <= 2 px |
| Centroid distance | 0.899 px | <= 2 px |
| Union RGB MAE | 0.0346 | <= 0.06 |
| Luminance correlation | 0.7541 | >= 0.70 |

Canonical emulator evidence is under
`reports/runtime/wp130-rpcs3-20260813-205033`. The TTY SHA-256 is
`6f86964e37a03cb8224970c40b4d344671fcb0e005f5ced42801006493770c74`;
the RPCS3 log SHA-256 is
`146edc272e0be94c9300410b77d557409a83437e31bfcad8aa6d89db778aa764`.

The `wp130-v0.9` rolling update retains exactly `PARAM.SFO` and
`USRDIR/EBOOT.BIN`. Its tested finalized package SHA-256 is
`fe76b747066b7c0e65718b5b0047e984fe3af9e37fa3b435fb0356f5faf5c3ca`.
It must not be redistributed.

## Remaining gate

WP-130B must compose several real static NIFs as a small lit interior, introduce
explicit material/atlas batch boundaries, retain scene ordering, and compare the
whole scene against a host reference. It must also move the extraction boundary
toward live OpenMW/OSG resolved render leaves. Alpha-tested objects, animation,
skinning, shadows, and streaming remain later gates.

No physical-console request is justified yet. The first expected hardware-only
gate remains HDMI frame-packed 3D negotiation, which RPCS3 cannot establish.

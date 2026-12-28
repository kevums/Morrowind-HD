# WP1318: live particle shader contract

WP1317 identified the unsupported additive fire program, but did not capture
its GLSL. This diagnostic records both observed particle programs once per
process, inside the existing opt-in main-scene census. It does not change
shader mapping, blend state, visibility, or rendering acceptance gates.

The captures preserve attached shader order, stage, raw source bytes, effective
OSG define strings, byte lengths, and individual SHA-256 identities. Each
program is limited to eight shaders and 1 MiB of source/define payload. The
closed-evidence inspector reconstructs CapturedCompatibility source assembly
and the exact program hash before comparing fire with smoke. The runner's
optional `-CaptureParticleShaders` collects and restores the two exact guest
paths only after the selected RPCS3 is stopped.

## First runtime and correction

V1 built and finalized successfully, including all 39 protected input checks,
zero inline register-save branches, and all five import checks (585 imports).
The isolated compiler still checks all 360 dependencies and the one-consumer
census header restriction. The relinker checks every other component archive
member unchanged against the exact WP1316 link control.

The closed V1 run, exec 66152, collected in 316.520 seconds. It crashed inside
the new capture at the first reached fire system. `memchr` at `0x025b4894`,
called by `_vfprintf_r`/`fprintf` and `captureParticleShader`, tried to read
`0x310c` (12556), the source-length argument. The active format pointer was
at `define_sha=%.64s`; preceding `%zu` conversions had not consumed their
arguments. SDK `newlib.h` explicitly leaves `_WANT_IO_C99_FORMATS` undefined
and describes `%zu` as one of those optional formats.

V2 uses `%u` with explicit unsigned casts for the already bounded byte lengths.
The empty V1 fire file is not valid shader evidence. The inspector rejected
the real failed capture without producing a success report. All 409 payload
and six owner-file identities and all four controller/configuration identities
still pass after the failed run. Details:
`reports/renderer/wp1318-capture-v1-failure.json`.

V2's census header SHA is
`8f962c077b156caa8e62cc614648542fb010cd6f22f1706ebae5e8f677e59c52`.
Its isolated native object compiled successfully via exec 97866, SHA
`6bd2648b750c39739927e5ead6490841e28fb6ce483a707ce92c8aac6846ff4f`.
The original engine object and protected inputs remain unchanged.

V2 link exec 39663 and finalizer exec 77913 completed with exit zero. All 39
protected inputs, zero register-save branches and all five import checks pass.
The native identities are recorded in
`reports/renderer/wp1318-shader-capture-build.json`; the V1 records carry a
`-v1` suffix. V2 raw ELF:
`79e0763030f57f96b710eb2714c873a6b45e4cf4d5835facd05ff7349cabb02e`.
V2 linked ELF:
`387de053e61f294dbca8daf6d2abb3947fc3c4c201555232523849311372e1f6`.
V2 EBOOT:
`b3cb652d2b6469812ff9bba10219ffbf22f17847c28363c1deb37d33333b5925`.

## Native fog constraints

The closed V2 run, exec 20741, collected in 317.510 seconds with zero fatal
or CELL_ENOMEM lines. Both four-stage programs reproduce their native hashes
exactly. Their effective OSG define strings are empty. The only source
difference is attached fragment shader 1, physical source line 103: `#if 0`
becomes `#if 1` immediately before `#define ADDITIVE_BLENDING`. The other three
attached shader sources are byte-identical. Captures are 37,800 bytes (fire)
and 37,801 bytes (smoke); the one-byte capture length difference is metadata.
Full source and hashes are retained in
`reports/renderer/wp1318-particle-shader-source-comparison.json`.

The captured active additive path fades RGB toward black instead of mixing in
weather fog color, using clamped linear `abs(view-space z)` distance. Radial fog,
exponential fog and sky blending are all disabled. Fog leaves alpha unchanged.
Existing WorldLit Cg linear fog is equivalent with RGB fog color zero. The
semantic evidence is `reports/renderer/wp1318-particle-fog-contract.json`.

The current RSX WorldLit fragment variant cache keys
only alpha-test state/reference. A black-fog variant must have a distinct cache
key and retain the existing retirement-epoch protection. The shared frame fog
state cannot change after draws begin (`updateWorldFrameState` rejects it).

Read-only Ninja inspection finds 11 engine consumers of the shader catalog,
including GameShellBootstrap, and five linked RSX runtime consumers. Three
additional RSX probe consumers are outside the engine's linked runtime. The
backend header affects GameShellBootstrap and three linked RSX runtime objects.
Any catalog/backend change must compile all affected linked consumers with
verified input identities; the census-only compilation shortcut is insufficient.

All eight unchanged street comparison controls and seven of eight rendering
checks pass. `no_lowering_skips` still fails as expected: fire is unmapped in
11 records, frames 190-200; smoke submits in three records, frames 198-200.
All 409 payload and six owner-file identities, four configuration/input hashes,
temporary profile removal and scoped shader-file cleanup pass. The captured
eighth main frame contains no successful particle submission. The particle
assessment therefore still fails inherited acceptance, complete system
accounting and capture coverage. No gate was relaxed.

The reviewed image shows the left building, terrain, three actors and HUD. The
right-hand door lacks its surrounding building while streaming; persistent
absence after streaming is not proven. Final residency is 109 versus control
108; both retire an actor and clear caches, with different timing. This is not
an isolated performance or memory improvement. Closed evidence:
`reports/runtime/wp1318-street-candidate-rpcs3-0002`. The selected RPCS3 and all
native producer sessions are stopped.

The original street fixture, mono 720p, balanced quality, far plane 4096 and
disabled distant terrain/object paging remain required. Capture I/O and
unpaused actor activity prevent an isolated timing claim. First-person depth
routing and other missing-object/rejection cases remain unresolved. No new
hardware package is promoted; WP1312 v2.37 remains the current delivery.

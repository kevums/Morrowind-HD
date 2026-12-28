# WP-785 legal triangle native-world submission

WP-785 passes the legal triangle native-world submission gate twice in RPCS3.
The exact 18,562,832-byte EBOOT has SHA-256
`9ca3615aa449eddc2d8343de6cb619d9c2873569734bb80d3a974ab50dd60fdd`.
Both static-interpreter runs loaded the generated diagnostic cell, remained in
the engine loop for the 30-second grace period, and emitted:

```text
OPENMW_PS3_NATIVE_WORLD_ACTIVE schema=1 leaves=2 draws=1 mapped=1 submitted=1 geometry_uploads=1
```

Each run also completed the TES3MP startup handshake against
`127.0.0.1:25565` and recorded zero fatal lines. This advances the boundary
from WP-780's geometry-free cell survival to one native draw submission backed
by one geometry upload.

## Legal fixture and renderer path

The test content is generated from repository code and contains no Bethesda or
third-party data. The 5,355-byte ESM3 fixture has 82 records and one reference
to `openmw_ps3_triangle`. Its 582-byte NetImmerse 4.0.0.2 NIF contains three
vertices, one triangle, normals, vertex colors, one UV set, and a base texture
binding. The bound texture is a generated 144-byte, 2x2 opaque-white DDS.

The native world bridge now emits one-shot binding, callback, observation, and
active markers. The active marker cannot be emitted unless extraction succeeds,
a draw reaches native submission, and at least one geometry upload occurs. The
RPCS3 runner's optional `RequireNativeWorldActive` gate parses that marker and
requires a grace period of at least 30 seconds.

The first observation in each passing run still records an internal rejected
attempt (`last_bridge=31`) before the successful draw. The result therefore
proves at least one complete native submission path; it does not claim every
world draw was accepted.

## Reviewed shader alias

The textured triangle first reached the native bridge but failed closed as an
unknown shader permutation. A temporary diagnostic build captured all four live
shader sources in attempt 09. The shadowed runtime program hash is
`cbb2c6f1be598104d0e226281e52c3c8455d8b39287d20eb53d8d5809988b761`.

Byte comparison against the certified `WorldLit` sources found identical
linked core helpers and exactly five preprocessor-only changes from `#if 1` to
`#if 0`: the vertex `linearizeDepth` and `getLinearDepth` helpers, plus the
fragment `distortion`, `viewDepth`, and `applyOcclusionDiscard` helpers. No
material, lighting, texture, or shadow active path differs. WP-785 therefore
adds one hash-specific `world_lit_reverse_z_off` alias to the existing
`WorldLit` native permutation. Other unknown hashes remain fail-closed, and the
temporary source-dump code is absent from the final build.

## RPCS3 evidence

Attempts 10 and 11 used RPCS3 `0.0.42-19745-2dc6cf01` with the static PPU
interpreter. They completed in 56.344 and 54.988 seconds. Both independently
observed session readiness, renderer handoff, engine entry, diagnostic content,
new-game start, interior change, cell activation, engine-loop survival, and the
native-world-active marker. Every evidence file is hash-pinned in the JSON
report.

The finalized 20,983,952-byte runtime package has SHA-256
`30ca27ee6fdcf4f66d28e1d65c8f8e5bc6e68795c2b90d16f7235fbeb4aab399`.
It intentionally does not contain the diagnostic content and is not the
hardware handoff package. The ignored RPCS3 diagnostic stage includes that
content but remains non-distributable as a stage image.

All 39 focused Python tests pass, relevant Python sources compile, the
PowerShell runner parses, the PS3 cross-build succeeds, and the host
`osg_program_permutation_test` passes its correctness checks and 262,144-lookup
cache exercise.

Physical testing is now meaningful, but the hardware handoff should be one
installable diagnostic package containing these generated fixtures. WP-790 is
to prepare that exact package and use hardware to validate the active marker
plus visible presentation. This checkpoint does not yet claim displayed
pixels, playability, full game assets, post-load TES3MP replication, or a
physical-PS3 pass.

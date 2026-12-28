# WP-120 offline shader pack, rolling manifest through WP970

Status: `emulator_tested_rolling_pack`; WP-120 base status: `complete`

The finite OpenMW-to-RSX shader pack now contains eight permutation-keyed
programs and fourteen unique VPO/FPO containers. It covers fixed textured UI,
fullscreen copy/resolve, alpha-tested shadow depth, a bounded lit-world path,
both passes of the water-ripple fragment/FBO fallback, the exact WP968 opaque
terrain base, and the exact WP970 two-texture first terrain-blend layer. No
runtime GLSL compiler is present on PS3.

| Check | Observed | Result |
|---|---:|---:|
| Programs / unique artifacts | `8` / `14` | PASS |
| Embedded VPO/FPO bytes | `26656` | PASS |
| Mapped finite identities / captured WP-110 permutations | `8` / `17` | BOUNDED |
| Vertex / fragment ucode bytes across program lookups | `5472` / `8720` | PASS |
| Vertex / fragment constants | `218` / `38` | PASS |
| Vertex attributes / fragment attributes | `21` / `36` | PASS |
| Unknown permutation rejected | `true` | PASS |
| Embedded artifact FNV-1a 64 | `0x66fd3ec09b48b16a` | PASS |
| WP970 Cell registry evidence | `reports/runtime/wp970-shader-registry-rpcs3-0004` | PASS |

WP-130K added the directly patched `ambientFloor` constant to `world_lit` and
keeps the WP-130J `shadow_alpha` color-encoded normalized-depth producer. The
world fragment container is now epoch-owned and immutable while in flight.
WP968 and WP970 subsequently append exact live terrain identities without
changing existing program identifiers. The table and hashes above describe the
current rolling lock; historical runtime reports retain their original counts.

Other desktop-captured and live permutations are not silently approximated.
They fail closed until WP-125/WP-130 demonstrates a need and adds a separately
hashed translation. This is the intended finite-pack policy, not a claim that
arbitrary third-party GLSL already works.

## Water ripple correction

WP-110 observed GLSL 4.4 compute only for the exterior water-ripple simulation.
Pinned OpenMW already defines a two-pass fullscreen fragment/FBO fallback. The
pack preserves those blobber and spring-simulation semantics rather than
requiring unavailable RSX compute support. Emitter lists longer than sixteen
are split into deterministic passes.

## Toolchain and distribution boundary

Each tracked source is locked to its SHA-256. The manifest records the pinned
`cgcomp`, `libCg.so` 3.1.0.13, explicit wrapper arguments, compiler-internal
profile/optimization flags, reflection, assembly-dump hash, and generated
microcode hash. Two clean offline builds and two clean PPU builds matched.

Neither `cgcomp` nor `libCg.so` is bundled, and generated `.vpo`/`.fpo` files
remain untracked. The tested microcode is embedded in `EBOOT.BIN`. Publication
of a release containing that generated microcode remains subject to a separate
review of the installed Cg 3.1 license; local development and emulator testing
do not silently waive that gate.

## RPCS3 and rolling update

Pinned RPCS3 `0.0.42-19745-2dc6cf01` parsed every embedded program, extracted
ucode, enumerated reflection, rejected an unknown hash, and passed the entire
WP-100/WP-105 regression chain. This is emulator evidence, not physical-console
timing evidence.

The historical v0.36 ambient-floor rolling update contained exactly
`PARAM.SFO` and `USRDIR/EBOOT.BIN`; its tested package hash remains recorded in
the WP130K evidence. WP970 creates no hardware package or hardware-test request.
RPCS3 is implementation evidence only, never physical-console proof.

WP-120 remains complete as the base policy. WP970 is the latest reviewed rolling
finite-pack extension, and WP971 next isolates malformed ordinary geometry.

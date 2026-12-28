# ADR 0008: Finite offline RSX shader pack

- Status: accepted
- Date: 2026-08-13
- Work package: WP-120

## Context

PS3 has no supported runtime GLSL compiler in this port, RSX has no compute
pipeline, and the pinned Cg compiler is a discontinued proprietary host tool.
WP-110 found a finite shader corpus, including a compute-only water-ripple path
on the desktop host.

## Decision

Key runtime lookup by the SHA-256 of a captured OpenMW permutation. Translate a
bounded set into tracked Cg sources, compile VPO/FPO containers only on the host,
lock every source/compiler/flag/dump/microcode hash, and generate reflection.
Unknown permutations and shader mods fail closed. Use OpenMW's existing
fullscreen fragment/FBO water-ripple fallback instead of RSX compute.

Do not bundle `cgcomp` or `libCg.so`, and do not track generated microcode.
Embedding generated microcode into a public release requires a separate Cg 3.1
license review.

## Consequences

The console needs no GLSL compiler and runtime behavior is deterministic. New
certified graphics profiles require explicit translations and hashes. Arbitrary
shader mods remain outside the initial guarantee. Shader fidelity is evaluated
at the WP-125/WP-130 image gates rather than inferred from successful compile.

## Verification

- `tools/build_shader_pack.py` validates the pinned tools and lock.
- Two offline builds and two PPU builds match byte-for-byte.
- `reports/shaders/wp120-shader-pack.json` records reflection and provenance.
- RPCS3 validates embedded program parsing, ucode, reflection, fail-closed lookup,
  and the prior native renderer regression chain.
- Physical hardware is not required for this work package.

## Revisit trigger

Revisit the pack when WP-125/WP-130 needs an unmapped observed permutation, an
open RSX compiler becomes practical, or legal review changes the allowed release
payload.

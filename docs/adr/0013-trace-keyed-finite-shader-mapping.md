# ADR 0013: Trace-keyed finite shader mapping

- Status: accepted
- Date: 2026-08-13
- Work package: WP-130D

## Context

WP-130C exposes the resolved `osg::Program` for each accepted world draw, but
PS3 cannot compile OpenMW GLSL at runtime. WP-120 therefore built a finite set
of offline Cg/RSX programs selected by permutation SHA-256 values observed in
the locked desktop trace. The missing boundary was a deterministic way to
derive that same trace key from a live OSG program without invoking OpenGL.

The trace hashes the exact bytes passed to `glShaderSource`, then hashes a
compact JSON array of attached `{sha256,stage}` records in GL shader-handle
order. In pinned OSG 3.6.5, OpenMW's program shader-list order is also the
creation/attachment order captured by the trace, including linked helper
shaders. OSG may rewrite sources for vertex aliases, matrix uniforms, display
variables, or StateSet-driven shader defines before the driver sees them.

## Decision

Reproduce OSG 3.6.5's source preparation and the desktop trace serialization
directly from the resolved `osg::Program` and current `osg::State`:

1. preserve `Program::getShader(i)` order;
2. run `State::convertVertexShaderSourceToOsgBuiltIns`, matching OSG's
   unconditional compile path;
3. reproduce OSG's define and `#version` concatenation when a shader declares
   StateSet define dependencies;
4. SHA-256 each final source and then the exact compact trace JSON; and
5. accept only a key present in the six-entry tracked finite catalog.

The SHA-256 implementation is local, endian-explicit, allocation-free for the
digest operation, and tested against standard vectors. The catalog is shared
by the OSG mapper and embedded RSX registry so the mapping strings have one
tracked source of truth.

Cache the result by retained program identity, shader identities, source
storage/length, OSG source-conversion flags, and active shader-define strings.
Because OSG 3.6.5 exposes no shader-source generation counter, the OpenMW
hot-reload and global-define mutation seams must clear the cache explicitly.
Sources containing OSG `$DISPLAY_SETTING` substitutions are rejected; none
occur in the locked OpenMW corpus and accepting them would require another
mutable cache-generation input.

Place a `FiniteShaderDrawSink` between `ResolvedDraw` extraction and the future
RSX resource sink. Known programs reach the downstream sink with a finite
`ProgramId`; unknown or unsupported programs are reported and skipped. A
downstream refusal still aborts extraction.

## Consequences

- No runtime GLSL compiler or driver query is needed for finite-pack lookup.
- All six supported trace permutations, 14 attachments, and 12 unique shader
  sources are verified from genuine `osg::Program` objects.
- Unknown shaders cannot silently select a fallback RSX program.
- Cached steady-state lookup does no shader-source hashing.
- OpenMW shader hot reload must call `ProgramPermutationCache::clear()` after
  in-place source mutation.
- This decision maps programs only. Geometry/image residency, RSX upload,
  sampler translation, and command emission remain the next lowering step.

## Revisit trigger

Revisit the trace key if a new OpenMW/OSG revision changes shader creation
order, source assembly, or driver-facing bytes. Add a new finite permutation
only after a reviewed desktop capture and offline Cg artifact exist; never map
an unknown hash by shader name or visual similarity.

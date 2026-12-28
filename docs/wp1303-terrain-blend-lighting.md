# WP1303: Apply the established terrain lighting fix to blend layers

WP1301 restores weighted terrain composition, but routes both first and later
layers through terrain_blend.vcg. That shader retained the dynamic point-light
loop removed from terrain_base.vcg in WP1103. The old compiled shader contains
two BRA instructions and one ARL instruction, matching the prior black-lighting
failure described in ADR 0094. WP1302 confirms that A8 main-display selection
alone does not restore the ground textures.

The candidate uses the same seven literal primary point-light accumulations as
the established base shader. Directional diffuse/specular and point diffuse/
ambient lighting remain; point-light specular follows the base shader's existing
omission. It retains the separate blend UV transform and vertex alpha, and the
fragment shader is byte-for-byte unchanged. Reflection requires directional
specular only; the existing upload guard skips optimized-away point entries.
A once-per-process marker follows an actual terrain blend draw submission.

The pinned Cg compiler check builds both the old source and candidate. All eight
checks pass: the control reproduces BRA/ARL, the candidate has no dynamic control
or relative addressing, all eight primary light slots and material/matrix
constants remain reflected, alpha/UV exports remain, and the fragment is
unchanged. The configured PPU backend syntax check passes. All 14 routing,
weighted-terrain, surface-marker and new lighting-marker audit tests pass.

Check evidence: artifacts/diagnostics/wp1303-terrain-blend-shader-check-v2 and
reports/renderer/wp1303-terrain-blend-compiler.json. The first check attempt hit
a CMakeCache parsing error before compilation; the empty v1 directory is not
shader evidence. The corrected parser only admits actual cache-key lines.

The 228-step full build and packaging completed successfully. All 15 restoration
checks, zero inline savres branches and 585 linked imports pass. The executable
contains exactly one copy of the checked 5,840-byte shader binary. Raw SHA is
52fd5dee6683a69a1fdac1e48a6b02092cf8e0b4bfdca558b0fa980a4e00c45d;
OPD 281040. EBOOT is
965a928fbc311e0fdc09dc9aab74fe8caffba90380752ce27e7131b70e73508a.

Runtime session 88482 completed: 321.223 seconds, no faults, all 34 general
nearby checks pass, minimum available memory 20,488,192 bytes. Stage:
artifacts/diagnostics/wp1303-terrain-blend-lighting-rpcs3-v1; evidence:
reports/runtime/wp1303-terrain-blend-lighting-rpcs3-0001.
All 409 payloads verify after runtime; only EBOOT differs from WP1301. The A8
selector is absent and the pregame record was restored.

The capture at frame 274 shows distinct rocky and soil/grass terrain where
WP1301/1302 had black ground. Water, rock, platform/rails, sky and HUD remain.
The following 15 main samples (268-282) retain ten weighted bases and 21 later
layers, with zero skips. The first sample (267) still has six weighted bases,
zero later layers and one skip. Preserve the four strict weighted audit failures.
The new branch-free marker, weighted source contract and bounded depth routing
pass; no extra terrain passes or textures were introduced.

Retain this scoped correction, with no full production baseline promotion.
The initial incomplete frame, populated actors/effects/hands, full terrain
reference comparison, stereo and physical frame time remain open. Weather is
uncontrolled between captures, so callback timings do not establish a performance
A/B. Report reports/renderer/wp1303-terrain-blend-lighting.json; ADR 0385.

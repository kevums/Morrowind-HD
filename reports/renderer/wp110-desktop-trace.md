# WP-110 desktop renderer trace corpus

Status: `complete`; evidence level: `desktop_trace_verified`.

The corpus uses exact OpenMW 0.51.0 revision `f4bec41444` and apitrace 14.0. Raw traces and legal game data are local-only; this report contains hashes and normalized renderer evidence.

| Scene | Trace bytes | Frames | Draws | Median draws/frame | Shader sources | Permutations |
|---|---:|---:|---:|---:|---:|---:|
| `menu` | 12348755 | 1111 | 96936 | 88 | 10 | 4 |
| `interior` | 112185647 | 521 | 112707 | 221 | 21 | 12 |
| `exterior` | 39587239 | 194 | 25116 | 178.0 | 27 | 16 |
| `exterior_stereo` | 121126048 | 460 | 159511 | 389.0 | 25 | 14 |

## Eye behavior

Desktop horizontal-split stereo records a median draw ratio of `2.185` versus mono. Two-eye behavior detected: `true`. This does not validate PS3 HDMI frame packing.

## Feature disposition

- `required_native_feature` — draw submission, render targets, resources, and shader binding. represent in the retained renderer membrane and lower to native RSX commands. Observed evidence count: 23.
- `eliminable_redundant_state` — repeated bindings and state assignments. deduplicate before RSX command emission. Observed evidence count: 17310.
- `preprocessable_by_content_tool` — desktop shader compilation plus static texture and mesh preparation. compile shader permutations offline and preprocess static resources; keep dynamic update paths explicit. Observed evidence count: 15.
- `emulatable_through_bounded_membrane` — fixed-function compatibility state, readback, query, and synchronization. translate the observed bounded subset; reject unclassified calls instead of exposing desktop GL. Observed evidence count: 19.
- `better_expressed_via_direct_render_records` — per-draw state, uniform changes, resource bindings, and pass order. emit compact immutable render records rather than replaying an OpenGL call stream. Observed evidence count: 35.
- `unsupported_initial_release_feature` — desktop compute, tessellation, indirect draw, and GL multiview entry points. replace observed water-ripple compute dispatch with OpenMW's pinned fragment-render fallback; exclude any other such entry point. Observed evidence count: 1.

## Compute-path finding

The exterior corpus observed `150` compute dispatches from the water-ripple simulation. This is not a feature cut: pinned OpenMW already contains a fullscreen-triangle fragment/FBO fallback, which is the selected PS3 path.

## Evidence boundary

Headless replay proves that each bounded trace is parseable and replayable on the capture host. It is not a PS3 timing result, a physical-console test, or proof of frame-packed HDMI output. The raw `.trace` files are intentionally ignored and may be regenerated with `scripts/capture-openmw-trace.ps1`.

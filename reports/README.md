# Reports

Generated reports are retained only when they are deterministic evidence for a
work-package gate. Runtime logs and transient audit output remain ignored until
reviewed.

Required WP-010 outputs:

- `cxx20-capability.json`
- `cxx20-capability.md`
- linker map and size report
- clean-rebuild hash comparison

Required WP-015 outputs are listed in the v0.2 handover and are generated only
after WP-000/WP-010.

WP-100 checkpoint evidence:

- `rsx/wp100-clear-triangle.json`
- `rsx/wp100-clear-triangle.md`
- `rsx/wp100-texture-index-state.json`
- `rsx/wp100-texture-index-state.md`
- `rsx/wp100-render-targets.json`
- `rsx/wp100-render-targets.md`
- `rsx/wp105-upload-epochs.json`
- `rsx/wp105-upload-epochs.md`

WP-110 deterministic desktop renderer evidence:

- `renderer/wp110-desktop-trace.json`
- `renderer/wp110-desktop-trace.md`
- `renderer/wp110-shader-corpus.json`
- `renderer/wp125-frontend-replay.json`
- `renderer/wp125-front-end-decision.json`
- `renderer/wp125-front-end-decision.md`

Raw apitrace files, runtime logs, game data, and local cache directories remain
untracked. The report hashes every source trace and preserves the normalized
resource, pass-order, shader, permutation, and one-eye/two-eye observations.

WP-120 deterministic offline shader evidence:

- `shaders/wp120-shader-pack.json`
- `shaders/wp120-offline-pack.json`
- `shaders/wp120-offline-pack.md`

Generated VPO/FPO containers and proprietary compiler/runtime binaries are not
tracked. The lock and reports retain source, tool, flags, dump, reflection, and
microcode identities.

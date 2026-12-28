# WP-090 Donor Policy Verification

Status: `verified`
Public donor: `387d2ea9edf8e7d5629589bdf47fd27891f5b34e`
Local ancestor: `38b05abcb4bbef29f4e04d649a6baab6c2f85d51`

## Dispositions

| Component | Source | Disposition | Destination |
|---|---|---|---|
| `PUBLIC-RSX-INIT-PRESENT` | `public` | `clean_room_adapt` | platform/ps3/rsx/RsxRenderDevice.cpp |
| `PUBLIC-RSX-SHADER-LIFECYCLE` | `public` | `concept_only` | platform/ps3/rsx/RsxShaderLibrary.cpp |
| `PUBLIC-RSX-HEURISTIC-UPLOAD` | `public` | `do_not_reuse` | none |
| `PUBLIC-QUAKE-FRONTEND` | `public` | `do_not_reuse` | none |
| `LOCAL-VIDEO-STEREO` | `local` | `concept_only` | WP-400 independent stereo probe |
| `LOCAL-RSX-COMPAT-PRESENT-UPLOAD` | `local` | `concept_only` | none for code; comparison cases for WP-100/WP-105/WP-125 |
| `LOCAL-SHADER-SOURCES` | `local` | `do_not_reuse` | none |
| `LOCAL-MOVE-INERTIAL` | `local` | `do_not_reuse` | none |

## Local snapshot drift

| Path | Status |
|---|---|
| `src/client/input/input_psmove_ps3.c` | `matches_snapshot` |
| `src/client/refresh/rsx/rsx_gl.c` | `drifted_since_snapshot` |
| `src/client/refresh/rsx/shaders/rsx_filter.fcg` | `matches_snapshot` |
| `src/client/refresh/rsx/shaders/rsx_fixed.fcg` | `matches_snapshot` |
| `src/client/refresh/rsx/shaders/rsx_fixed.vcg` | `matches_snapshot` |
| `src/client/refresh/rsx/shaders/rsx_lightmap.fcg` | `matches_snapshot` |
| `src/client/refresh/rsx/shaders/rsx_lightmap.vcg` | `matches_snapshot` |
| `src/client/vid/glimp_ps3.c` | `drifted_since_snapshot` |

## Enforcement result

No literal copy is authorized. Public direct-RSX initialization/present behavior may be reimplemented
clean-room against platform APIs. Public shader packaging is concept-only; public heuristic upload reuse
and the Quake frontend are prohibited. The mutable local tree is capped at concept-only, with local shaders
and Move code explicitly marked do-not-reuse. Drift does not update or invalidate the WP-015 snapshot; it
demonstrates why exact hashes, independent requirements, and original implementation tests are required.

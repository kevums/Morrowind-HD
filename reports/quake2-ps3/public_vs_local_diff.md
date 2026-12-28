# Quake II PS3 Public Baseline vs Exact Local Checkout

## Identity warning

This is an architectural comparison, not a Git diff between two revisions of one repository.

| Role | Repository | Commit | State |
|---|---|---|---|
| Canonical revision-0.2 public donor | `https://github.com/TooManySugar/yquake2-ps3` | `387d2ea9edf8e7d5629589bdf47fd27891f5b34e` (`v0.03`) | Public, clean, still the remote master at audit time |
| Local checkout's public ancestor | `https://github.com/bucanero/quake2-ps3.git` | `38b05abcb4bbef29f4e04d649a6baab6c2f85d51` (`v0.1-alpha`) | Public, clean remote master |
| Exact local source snapshot | Bucanero HEAD plus dirty working tree | same HEAD | 55 tracked files changed and 13,471 untracked entries; native RSX core is untracked |

The canonical public donor uses a `ref_rsx` refresher structurally derived from GL3. The exact local source uses Yamagi's GL1 frontend feeding a separate, locally implemented native RSX compatibility layer under `src/client/refresh/rsx/`.

## Material differences

| Area | Public baseline `387d2ea` | Exact local checkout | Material effect on OpenMW plan |
|---|---|---|---|
| Repository lineage | TooManySugar fork, public PS3 v0.03 | Bucanero v0.1-alpha plus a very large uncommitted worktree | Treat these as two independent donors; do not describe local files as unpublished changes to `387d2ea` |
| Hardware renderer target | Dedicated `Makefile.ps3_rsx` / `ref_rsx` | `Makefile.ps3` switch `PS3_NATIVE_RSX=1`; GL1 frontend plus untracked `rsx_gl.c` and `rsx_backend.c` | Confirms a second viable frontend boundary, but not OSG compatibility |
| Renderer API | Direct `librsx`/GCM, no active RSXGL/OpenGL runtime | Direct `librsx`/GCM, no `-lrsxgl` or OpenGL library; 39 GL-like frontend calls resolve to local entry points | Confirms ADR-010's no-RSXGL-runtime conclusion; adds a bounded GL-semantics design reference |
| Shader pipeline | Offline Cg to VPO/FPO, embedded with `bin2s`, 64-byte aligned microcode | Offline Cg to VPO/FPO through PSL1GHT rules, embedded with `bin2o`, three program families (fixed, combined lightmap, display filter) | Adds a larger local example; OpenMW still needs a pinned, hashed, legally reviewed microcode pack |
| Dynamic vertex/index lifetime | Approximately 5 MiB/2 MiB buffers and 2D pools with admitted heuristic reuse hazards | 8 MiB vertex, 2 MiB index, 8 MiB static, and rotating 8/16 MiB UI paths; flip completion before frame reset and `rsxFinish` on overflow | Local source lowers donor risk, but OpenMW's required label-fenced epochs and stress tests remain unchanged |
| Textures | RSX-local upload/conversion reference | Copy-on-update retirement, bounded retired allocation budget, cache invalidation, forced finish under pressure | Useful concept evidence; not directly portable to OpenMW resource threading |
| Scanout buffers | Four RSX-local color buffers | Two RSX-local color buffers | Local design is more compatible with the PS3 memory budget, but OpenMW must rebudget every display profile |
| Depth / surface | Z16 and the public refresher's GCM surface | Z24S8, X8R8G8B8, no MSAA; optional tiled targets/Z-cull | Adds a relevant surface alternative; tiled/Z-cull remains an optional measurement path |
| Present and backpressure | Labels, callbacks, event queue/port, prepare-flip chain | `gcmSetFlip`/flush/wait-flip plus bounded status polling; label drain only for live mode switches | Both are references. OpenMW should encapsulate present policy and compare PPU cost, latency, and failure behavior |
| Frame-packed stereo | Not implemented; constants/TODO residue only | Active `VIDEO_RESOLUTION_720_3D_FRAME_PACKING`, blocking mode transition, 1280x1470 target, two eye passes, off-axis projection, viewport/scissor routing, 30-line gap, one flip | Overturns the local-source assumption only. It provides a candidate design, but WP-400 remains an independent hardware probe |
| Stereo depth | No native frame-packed control | Archived live `ps3_stereo_depth`, clamped 0.0–2.0 and multiplied into eye separation | Supports the new `REQ-STEREO-DEPTH-SCALER` product requirement; OpenMW owns its units, comfort bounds, and UI |
| Display profiles | Mono public reference | Local menu/presets include 720p/60 and 1080p/30 targets plus stereo | Treat target claims as goals until measured with OpenMW content and real hardware |
| Move | Not a principal public renderer finding | One-controller inertial libgem path, no Eye position tracking, no Nav, no dual Move | Reuse only GEM/SPURS lifecycle ideas; it does not reduce WP-300/WP-320/WP-330 scope |
| CFW/SDK assumptions | PSL1GHT homebrew environment | PSL1GHT, `librsx`, `gcm_sys`, `libgem`, SPURS, sysmodule, host Cg Toolkit | Same broad homebrew assumption; exact compiler, PSL1GHT, Cg Toolkit, firmware, and signing inputs are not pinned in the Quake tree |
| Hardware evidence | Public donor supports mono renderer reconnaissance, not native stereo | Local README claims many physical passes; shared artifacts prove an older native-RSX run but omit the claimed v1.37 stereo trace/photos | Never elevate source or README claims to strict stereo hardware proof without the missing artifact set |
| Source provenance | Public commit and license are pin-able | Critical RSX, Move, and shader files are untracked and lack file-level authorship/license declarations | Concept-only reuse until provenance and intended license are confirmed |

## Relevant Git delta inside the local checkout

The tracked files most relevant to WP-015 differ from local HEAD as follows:

| Path | Added | Deleted |
|---|---:|---:|
| `Makefile.ps3` | 71 | 13 |
| `README_PS3.md` | 957 | 13 |
| `src/client/cl_screen.c` | 151 | 21 |
| `src/client/input/input_ps3.c` | 153 | 1 |
| `src/client/refresh/soft/sw_ps3_gsm.c` | 263 | 22 |
| `src/client/vid/glimp_ps3.c` | 477 | 35 |

The untracked native RSX and Move source adds another 7,070 lines across the compatibility header, backend, renderer, five shader files, and two Move files. Build directories and proprietary Quake data are not donor source and are excluded from reuse.

## Planning consequence

Revision 0.2 remains correct about the canonical public donor. The exact local checkout materially differs and closes useful source-level questions, but it does not remove the OpenMW renderer-route pivot gate, the independent frame-packed hardware probe, the label-fenced upload requirement, or the full optical Move work.

# WP-015 Local Quake II PS3 Manual Verification

Status: source audit complete; provenance and strict stereo-hardware proof remain open
Audit capture: 2026-08-13 16:19:38 -05:00
Manual verification cut: 2026-08-13 16:26:52 -05:00

## Scope and identity

The inspected directory was read-only throughout this task:

- Absolute path: `F:\DEV\QuakeIIPS3\q2ps3`
- Git remote: `https://github.com/bucanero/quake2-ps3.git`
- Branch: `master`
- HEAD and `origin/master`: `38b05abcb4bbef29f4e04d649a6baab6c2f85d51`
- Describe: `v0.1-alpha-dirty`
- Submodules: none
- Cached changes: none
- Working tree: 55 tracked files changed (54 modified, 1 deleted), 7,257 insertions, 898 deletions, plus 13,471 untracked entries at the verification cut
- Remote verification: `git ls-remote origin master` returned the same HEAD

This is not the handover's public reference repository. The canonical public reconnaissance remains pinned to `TooManySugar/yquake2-ps3` commit `387d2ea9edf8e7d5629589bdf47fd27891f5b34e`. The local checkout instead starts from Bucanero's older public tree and contains extensive uncommitted PS3 work.

The generated audit reports are:

- `yquake2_ps3_audit.json`: SHA-256 `7c2d9daddfe01466b1b5c040ce76a58f8bb99fc0529acf5ba846bbbc9fd0923b`
- `yquake2_ps3_audit.md`: SHA-256 `9f60fe03291495b016403cff540d81af5dd62c23df90b8b123734b932e1ea2a2`

The Windows regression invocation failed with `WinError 193` because the supplied harness attempts to execute a Python script directly. The supplied files were not modified. The identical regression test passed under WSL, and the audit then completed under WSL. The machine report is heuristic; the conclusions below supersede its classifications where noted.

The Quake II tree was active during inspection: a `build-rsx-v175` directory appeared after the audit output was written. The relevant source hashes were rechecked and still matched the hashes captured in `yquake2_ps3_audit.json`.

## Relevant source snapshot

| Path | State | SHA-256 |
|---|---|---|
| `Makefile.ps3` | modified | `70fb545a01eaa8ab6b3a756d8aa2af0d6b84e315232851e36e6cd0fec490529d` |
| `README_PS3.md` | modified | `e2e51e840fe09eb2dea902df84a6b01b8b5ce9ad9f502d995165a7516104c4d5` |
| `src/client/vid/glimp_ps3.c` | modified | `84f8da105d2ade10f3f79f827a2e916d1aff1d82056ae639ea255e286ca565f3` |
| `src/client/cl_screen.c` | modified | `cfa780e3834eff95fe53d2b9583c73a64ce2cc924ab8b9a9df1b65c924a34232` |
| `src/client/refresh/soft/sw_ps3_gsm.c` | modified | `b5b4b06bd475a4b454f58c034199e692e638d86aa8f8d7bfb48218ae0763d231` |
| `src/client/refresh/rsx/header/rsx_gl.h` | untracked | `ade094271d6c4c09c1013c5a81bc0fb5494699c097dd91abbd806261be6ab107` |
| `src/client/refresh/rsx/rsx_backend.c` | untracked | `836e6a792104f49bb0e6fef05b40a4ac685fd15131ca02143b147b6e45644428` |
| `src/client/refresh/rsx/rsx_gl.c` | untracked | `87590ec39e13b642a598387a7439c1b23894df01c7a16bd1683016f5765ea011` |
| `src/client/input/input_psmove_ps3.c` | untracked | `538131347abc3704fc98aa39a099050ac885066d9140d23795f90ce232bfd7d4` |

## Q1 — active renderer API

Answer: the hardware build is a direct `librsx`/GCM renderer behind a deliberately small GL1-shaped compatibility surface. It does not link or load an RSXGL library.

Evidence:

- `Makefile.ps3:20` defaults `PS3_NATIVE_RSX` off; `Makefile.ps3:140-159` selects the native RSX sources when it is `1`.
- `README_PS3.md:47-54` identifies `make -f Makefile.ps3 PS3_NATIVE_RSX=1` as the native hardware target and states that no OpenGL library is linked.
- `Makefile.ps3:258` links `-lrsx -lgcm_sys` and contains no `-lrsxgl`, `-lGL`, EGL, or GLES library.
- `src/client/refresh/rsx/header/rsx_gl.h:2-6` explicitly calls the API a minimal GL1 surface and says it is not a general OpenGL implementation.
- `src/client/refresh/rsx/header/rsx_gl.h:15` includes PSL1GHT `rsx/rsx.h` directly.
- `src/client/refresh/rsx/rsx_gl.c:2-4` describes a fixed-function compatibility layer that performs the real work on RSX.

The automated inventory found 39 unique active `gl*`/`qgl*` semantic calls in the GL1 frontend, 66 unique active `rsx*` calls, 15 unique active `gcm*` calls, and 6 unique active `video*` calls. The `gl*` names are locally implemented entry points, not external OpenGL calls. Important active RSX/GCM families include shader loading, texture state, vertex/index submission, transfer, cache invalidation, surfaces, labels, and flips. The full unique lists and file/line samples remain in the generated JSON.

Automated result corrected: `answered_rsxgl_or_gl` was a false positive caused by GL-compatible names. The result is `direct_librsx_gcm_with_internal_bounded_gl1_surface`.

## Q2 — shader compilation, embedding, and runtime binding

Answer: five untracked Cg-style shader sources are compiled offline to VPO/FPO, converted to linked binary objects, exposed through generated headers, then loaded and parameterized through `librsx`.

Evidence:

- `Makefile.ps3:10` delegates platform rules to `$(PSL1GHT)/ppu_rules`.
- `Makefile.ps3:295-299` discovers `.vcg` and `.fcg` inputs and derives `.vpo`/`.fpo` outputs.
- The currently pinned OpenMW PSL1GHT `ppu_rules:87-93` uses `cgcomp -v` for vertex programs and `cgcomp -f` for fragment programs. The exact toolchain that produced the Quake artifacts is not recorded in the Quake checkout.
- `Makefile.ps3:311-314` includes the shader object files in the link; `Makefile.ps3:365` makes `rsx_gl.o` depend on all five programs.
- `Makefile.ps3:375-381` converts VPO/FPO binaries to objects with `bin2o`.
- `src/client/refresh/rsx/rsx_gl.c:4013-4018` obtains vertex/fragment microcode, copies fragment microcode into 64-byte-aligned RSX-local memory, and converts it to an RSX offset.
- `src/client/refresh/rsx/rsx_gl.c:4019-4053` resolves constants/attributes by name for fixed, lightmap, and display-filter programs.
- `src/client/refresh/rsx/rsx_gl.c:1871-1920` loads the selected programs and updates constants at draw time with cached program state.

The shader source files do not carry file-level copyright/license declarations. `cgcomp` is only a wrapper and reports that the host Cg Toolkit shared library must be installed; the toolkit license and compiled-microcode redistribution terms require a separate legal/toolchain review before an OpenMW shader pack is distributed.

Automated result confirmed, with the added provenance and reproducibility caveats.

## Q3 — vertex/index allocation, upload, draw, and lifetime

Answer: the audited native path uses explicit aligned arenas and source-visible completion points. It does not contain the public donor's admitted hope-based overwrite policy. Classification: `safe_by_source_inspection_hardware_validation_pending`.

Geometry layout and allocation:

- `src/client/refresh/rsx/rsx_gl.c:23-40` defines a two-buffer scanout, an 8 MiB dynamic vertex arena, a 2 MiB index arena, an 8 MiB static arena, 8/16 MiB UI arena variants, and a bounded 16 MiB retired-texture budget.
- `src/client/refresh/rsx/rsx_gl.c:50-68` defines a 40-byte vertex containing float3 position in a padded float4, float2 UV, and float4 color/lightmap UV; compile-time checks enforce size/alignment.
- `src/client/refresh/rsx/rsx_gl.c:1818-1839` binds position, UV, and color/lightmap attributes as F32 with a 40-byte stride.
- `src/client/refresh/rsx/rsx_gl.c:3833-3843` allocates the local dynamic vertex and 16-bit index arenas at 128-byte alignment when the mapped-main-memory path is unavailable.
- `src/client/refresh/rsx/rsx_gl.c:3864-3869` allocates the persistent static-vertex arena at 128-byte alignment.

Upload, draw, and cache publication:

- `src/client/refresh/rsx/rsx_gl.c:1740-1757` performs checked pointer-to-offset conversion.
- `src/client/refresh/rsx/rsx_gl.c:1971-2021` publishes XDR cache lines, transfers UI vertices main-to-local, invalidates the RSX vertex cache, and advances an append-only destination.
- `src/client/refresh/rsx/rsx_gl.c:2075-2093` uses a PPU ordering barrier and generation-scoped vertex-cache invalidation.
- `src/client/refresh/rsx/rsx_gl.c:2097-2128` submits non-indexed arrays.
- `src/client/refresh/rsx/rsx_gl.c:2131-2164` publishes vertices and 16-bit indices and calls `rsxDrawIndexArray`.

Retirement and overflow:

- `src/client/refresh/rsx/rsx_gl.c:1721-1734`, `2284-2293`, and `2357-2369` call `rsxFinish` before reusing an overflowing arena from offset zero.
- `src/client/refresh/rsx/rsx_gl.c:2001-2008` also finishes before exceptional UI-local reuse.
- `src/client/refresh/rsx/rsx_gl.c:4429-4457` acquires a new frame only after the prior queued flip completes and only then releases retired textures.
- `src/client/refresh/rsx/rsx_gl.c:4472-4531` resets or performs a flip-fenced ring wrap after that completion point.
- `src/client/refresh/rsx/rsx_gl.c:1325-1353` forces a finish before retired-texture budget reuse.
- `src/client/refresh/rsx/rsx_gl.c:4653-4678` flushes a successful flip and forces a finish when flip queuing fails.

Direct answer: no audited allocation region is intentionally overwritten while RSX may still consume it. Overflow stalls are conservative and expensive, and the correctness argument relies on PSL1GHT's flip-completion contract. OpenMW must still implement its own label-fenced segmented epochs, telemetry, and overflow stress tests; this Quake policy is evidence, not a drop-in allocator.

Automated result corrected: most of its 240 `unsafe_upload_wrap` hits were lexical matches in comments, documentation, or safe fenced-wrap paths.

## Q4 — framebuffer and present path

Answer: the local native path has a complete double-buffered display/present chain. It is materially different from the four-buffer/event-queue public donor design.

- `src/client/vid/glimp_ps3.c:65-67` defines a 1 MiB command buffer, 32 MiB host I/O memory, and label 255.
- `src/client/vid/glimp_ps3.c:478-490` calls `rsxInit`; `src/client/vid/glimp_ps3.c:632-641` allocates the 32 MiB host block at 1 MiB alignment.
- `src/client/vid/glimp_ps3.c:423-455` resolves the selected video mode and configures XRGB/pitch/aspect with blocking `videoConfigure`.
- `src/client/refresh/rsx/rsx_gl.c:23` selects two display buffers.
- `src/client/refresh/rsx/rsx_gl.c:3705-3751` allocates two RSX-local color buffers and one RSX-local depth buffer, using linear or optional tiled pitch/alignment, checks offsets, and registers each color buffer with `gcmSetDisplayBuffer`.
- `src/client/refresh/rsx/rsx_gl.c:4057-4073` constructs an X8R8G8B8, Z24S8, no-MSAA `gcmSurface`; the normal type is linear, with optional tile/Z-cull setup elsewhere.
- `src/client/refresh/rsx/rsx_gl.c:1248-1276` provides bounded flip backpressure using `gcmGetFlipStatus`, callback polling, sleep, timeout, and reset.
- `src/client/refresh/rsx/rsx_gl.c:4260-4265` queues and flushes the initial flip.
- `src/client/refresh/rsx/rsx_gl.c:4420-4464` waits for the preceding flip, toggles the draw buffer, binds it, and clears the acquired target.
- `src/client/refresh/rsx/rsx_gl.c:4628-4678` flushes draws, queues `gcmSetFlip`, flushes the command buffer, queues `gcmSetWaitFlip`, and uses a full finish on failure.
- `src/client/refresh/rsx/rsx_gl.c:4682-4685` selects VSYNC or HSYNC flip mode.
- `src/client/vid/glimp_ps3.c:429-445` uses a backend label to drain RSX before a live video-mode switch.

There are no present VBlank callbacks, PPU event queue, or event port in this local native path. Backpressure is a bounded status poll. Shutdown has explicit XMB-exit handling and avoids waiting behind a display queue already reclaimed by GameOS (`src/client/refresh/rsx/rsx_gl.c:4277-4283`, `src/client/vid/glimp_ps3.c:710-714`).

Automated result corrected: `partially_answered` was false; the present path is complete in source.

## Q5 — native frame-packed stereo

Source classification: `candidate_native_framepacked_source_path`.

Implementation evidence:

- `src/client/vid/glimp_ps3.c:112-154` distinguishes native frame packing from top/bottom compatibility, checks `VIDEO_RESOLUTION_720_3D_FRAME_PACKING`, and disables stereo when unavailable.
- `src/client/vid/glimp_ps3.c:372-472` performs a live, drained, blocking mode transition and reports native 720p stereoscopic frame packing.
- `src/client/vid/glimp_ps3.c:599-625` archives stereo enable/output/depth and validates depth in the range 0.0–2.0.
- `src/client/cl_screen.c:1601-1627` renders two passes and applies the live user depth multiplier to the signed eye separation.
- `src/client/refresh/gl1/gl1_main.c:1031-1037` uses asymmetric/off-axis frustum shift based on convergence and eye separation.
- `src/client/refresh/rsx/rsx_gl.c:41` defines a 720-line eye.
- `src/client/refresh/rsx/rsx_gl.c:3671-3684` recognizes a 1280-wide surface of at least `720 + 30 + 720` lines.
- `src/client/refresh/rsx/rsx_gl.c:4577-4624` routes the first and second eye to the top and bottom 720-line regions, preserving the HDMI gap and handling depth zero by eye-pass order rather than separation sign.
- `src/client/refresh/soft/sw_ps3_gsm.c:93-104` implements the same 720/30/720 layout for the software path.

The source therefore contains substantially more than a mode constant: capability check, mode negotiation, two eye passes, off-axis projection, packed-surface routing, gap handling, stereo-aware viewport/scissor, and one flip after both eyes.

Hardware evidence found in the directory is insufficient for the strict final label:

- `build-rsx-v113/physical-ps3-base1-boot-trace.log` and `physical-ps3-gameplay-contact-sheet.jpg` support a generic native-RSX physical-console run, not frame-packed negotiation or a two-eye test.
- `build-rsx-v118/physical-v118-contact-sheet.jpg` is byte-identical to the v1.13 contact sheet.
- No non-RPCS3 log in the shared Quake tree contains `0x81`, `1280x1470`, or a frame-packed/stereo routing marker.
- `README_PS3.md:232-243` claims physical v1.37 photographs and a trace, but those artifacts are not present under `build-rsx-v137` or elsewhere in the shared Quake directory.
- RPCS3 logs and captures exercise the source path but cannot establish HDMI InfoFrame behavior or a television's 3D-mode transition.

Required to promote the classification to `real_hardware_validated_native_framepacked`: an exact EBOOT/source hash pair, display negotiation trace showing the 3D mode and 1280x1470 surface, left/right/gap test-pattern evidence on a real 3D display, and measured pair cadence.

Automated result corrected: `not_implemented_in_inspected_checkout` is false for the exact local source.

## Move relevance outside the five renderer questions

The local checkout also contains a useful but limited Move precedent:

- `src/client/input/input_psmove_ps3.c:1-7` explicitly uses inertial input and says optical tracking is future work.
- `src/client/input/input_psmove_ps3.c:155-177` sizes and initializes GEM for a maximum of one Move controller.
- `src/client/input/input_psmove_ps3.c:253-267` reads angular velocity and buttons only.
- `Makefile.ps3:258` links `-lgem -lspurs -lsysmodule`.

It is not a donor for the required Eye-tracked free-motion hand, two Move controllers, Navigation Controller, or ArcDash. It is only a concept reference for module/SPURS/GEM lifecycle, inertial fallback, and button dispatch.

## Manual disposition

- Q1: direct `librsx`/GCM with an internal bounded GL1 semantic surface; no RSXGL runtime.
- Q2: offline Cg to VPO/FPO, binary-object embedding, reflected parameter lookup, RSX-local fragment microcode.
- Q3: source-visible safe retirement; conservative finishes on overflow; revalidate independently for OpenMW.
- Q4: complete two-buffer flip/status-poll chain.
- Q5: working candidate source path plus emulator evidence; strict physical-frame-packed proof artifacts absent.
- Quake source copied into OpenMW during WP-015: none.

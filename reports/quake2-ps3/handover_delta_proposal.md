# Proposed Revision 0.3 Delta — Exact Local Quake II Audit

Proposal only. The canonical revision-0.2 handover has not been rewritten.

## Executive delta

Revision 0.2 correctly characterizes its pinned public donor, `TooManySugar/yquake2-ps3@387d2ea9...`: direct RSX, offline shaders, unsafe heuristic public upload reuse, a complete four-buffer present chain, and no active native frame-packed stereo.

The exact local directory is a different lineage and materially different implementation. It is `bucanero/quake2-ps3@38b05abc...` plus extensive uncommitted work. Its native hardware target uses Yamagi's GL1 scene frontend over a local direct-RSX compatibility layer, a conservative two-buffer present path, source-visible fenced/finished upload reuse, active 1280x1470 HDMI frame packing, and a live 0.0–2.0 stereo depth multiplier.

This is new source evidence, not a reason to relax OpenMW's proof gates. The local critical files are untracked, their provenance is unresolved, and the claimed v1.37 physical stereo artifacts are absent from the shared directory.

## Assumptions confirmed or overturned

| Revision-0.2 statement | Disposition | Proposed revision-0.3 wording |
|---|---|---|
| The public donor is direct RSX, not an RSXGL runtime | Confirmed | Keep unchanged; add that the exact local tree also links only `librsx`/GCM despite internal `RSXGL_*` naming |
| The public donor compiles Cg offline and embeds VPO/FPO | Confirmed | Keep; add local `bin2o` fixed/lightmap/filter example and record Cg Toolkit legal/reproducibility gate |
| The public donor's dynamic upload reuse is unsafe | Confirmed for the public commit | Keep prohibition; add that the local alternate implementation waits for flip completion and finishes before overflow reuse, but OpenMW still requires label-fenced epochs |
| The public donor has a complete four-buffer event-driven present chain | Confirmed | Keep; add the local two-buffer status-poll chain as a second design to compare |
| Quake II does not implement native frame-packed stereo | Confirmed only for the public donor; overturned for exact local source | State explicitly that local source is a candidate implementation, while the public baseline remains no-stereo and real-hardware proof remains open |
| The exact local checkout may materially differ | Confirmed | Mark R16 as realized and controlled by the WP-015 snapshot/delta process |

## Proposed architecture changes

1. Keep `RsxRenderDevice` as the shared native substrate.
2. Add the local GL1-to-RSX layer as evidence for the `hybrid` frontend candidate: direct semantic world records plus a bounded GL-like utility surface. It is not evidence that OSG can run unchanged.
3. Evaluate both public four-buffer/event-driven and local two-buffer/poll-driven present designs in `RsxPresentChain`; select from memory, PPU cost, latency, and failure data.
4. Keep OpenMW's label-fenced segmented upload epochs. Borrow the local donor's append-only address rotation, cache-publication observations, conservative overflow behavior, and telemetry ideas only as concepts.
5. Keep WP-400 independent. Use the local source to sharpen its probe: capability query, blocking mode confirmation, 1280x1470 surface, 720/30/720 pattern, eye-order independent of separation sign, viewport/scissor isolation, one flip per pair, and live depth-zero behavior.
6. Keep the user-facing stereo depth control in `REQ-STEREO-DEPTH-SCALER`; do not inherit Quake's units or numeric range without an OpenMW comfort/camera design review.

## Donor changes

Add as concept-only local references, pinned by the hashes in `reuse_candidate_manifest.json`:

- `glimp_ps3.c` video-mode negotiation and live reconfiguration;
- `rsx_gl.c` bounded GL1 semantics, double-buffer present, upload retirement, and packed-eye routing;
- offline fixed/lightmap/filter shader packaging pattern;
- GEM/SPURS/module lifecycle for inertial fallback.

Do not add as donors:

- the Quake GL1 BSP/PVS/material frontend;
- the software renderer;
- build directories, EBOOTs, PKGs, screenshots containing game content, or PAKs;
- any untracked source before provenance/license closure;
- Quake's one-Move inertial implementation as a substitute for optical single/dual Move work.

## Work-package delta

| Work package | Proposed change |
|---|---|
| `WP-015` | Source/manual audit complete. Leave strict physical stereo classification and local-source provenance as explicitly open evidence items rather than pretending the whole package is hardware-certified. |
| `WP-090` | Consume the new manifest. Permit concept-only clean-room adaptation now; require provenance closure before any literal source reuse. |
| `WP-100` | Add a two-buffer present microtest alongside the public four-buffer reference. |
| `WP-105` | No relaxation. Include flip-fenced reset as a comparison case, but retain label-fenced epochs, high-water/stall telemetry, and deliberate overflow tests. |
| `WP-110` | Add Cg Toolkit/compiler licensing, version, flags, and generated-microcode hashes to the offline shader-pack acceptance criteria. |
| `WP-125` | Include `hybrid bounded semantic surface` in the measured route comparison; do not call it RSXGL. |
| `WP-300`/`WP-320`/`WP-330` | No scope reduction. Local Quake Move is single-controller inertial-only and supplies no camera/Nav/dual-Move proof. |
| `WP-400` | Remains independent and real-hardware gated. Add the local mode/surface/eye-routing behavior as probe test cases, not as certification. |
| `WP-710` | No change to the dual-Move plus frame-packed 30 fps release gate. |

## Risk delta

| Risk | Change |
|---|---|
| `R15` unfenced upload reuse | Lowered for the audited local Quake source, unchanged for OpenMW until WP-105 proves its own epochs |
| `R16` local checkout materially differs | Realized; impact controlled by exact hashes, public-vs-local separation, and rolling audit deltas |
| New: local donor source drift | High until the Quake work is committed or hash-archived; never reference only a mutable directory path |
| New: untracked donor provenance | High for literal reuse; mitigated by concept-only status and author/license confirmation |
| New: Cg Toolkit redistribution/reproducibility | Medium-high; mitigated by a separately installed compiler, legal review, exact tool lock, and generated-output manifest |
| Frame-packed hardware uncertainty | Lowered at source level, unchanged at release level because exact physical negotiation/test-pattern artifacts are missing |
| Move feasibility | Unchanged; local code does not address optical tracking, two controllers, Navigation Controller, or camera/SPU cost |

## Required pins for revision 0.3

- Canonical public donor: `TooManySugar/yquake2-ps3@387d2ea9edf8e7d5629589bdf47fd27891f5b34e`
- Local ancestor: `bucanero/quake2-ps3@38b05abcb4bbef29f4e04d649a6baab6c2f85d51`
- Exact local critical-file hashes: `local_manual_verification.md`
- Machine audit hashes: `local_manual_verification.md`
- Reuse dispositions: `reuse_candidate_manifest.json`
- Canonical base requirements SHA-256: `122aa89f414e619c2d8535d0ab873dd5a3d0ed474099be8ded10ad990a83be70`
- Public reconnaissance SHA-256: `8b64bb14e03459d0aea0844055724421f3bde7717830248ac598746ff4a3a05b`

## Evidence still missing

For Quake source classification, if desired:

- exact v1.37-or-newer source and EBOOT hash pairing;
- real-PS3 log showing mode ID/capability, completed blocking transition, 1280x1470 dimensions/pitch, and successful flip cadence;
- photo/video or capture of an unambiguous left/right/gap pattern on a 3D display;
- real-console 30-pair/s stats for the exact build;
- provenance/license declarations for the untracked files.

For OpenMW release certification, all independent WP-400 and WP-710 hardware evidence is still required regardless of whether the Quake artifacts are later supplied.

## Promotion recommendation

Promote this delta into revision 0.3 only after review. Promotion must preserve all public-baseline statements as public-baseline statements, add a separate local-source section, and retain every mandatory display, Move, upload-safety, and combined-mode target.

# WP1388 full scene cleanup candidate

WP1388 adds missing resource reclamation when a game state is cleared, before a
saved world or New Game is loaded. The PS3 candidate compiles and links; runtime
recovery and nearby scenery are not yet verified. The full port goal is active.
The latest hardware package remains WP1385 v2.47. ROOT is WP1350 and was not built
directly. This candidate retains the WP1386 tutorial/controller work.

## Evidence and diagnosis

WP1387 completed ordinary chargen but lost nearby buildings after save/reload.
Its closed log has 1,176 post-load residency updates, all memory-blocked with
zero activations and 2,990,080 bytes of kernel availability. Those updates retire
no objects, so the existing retirement-only reclamation branch never runs.

The retained scene's full `Scene::clear` unloads cells and clears the preloader
but omits the native resource cache, terrain view cache, synchronous deferred
unrefs, resource-manager caches and allocator trim. Its interior-transition path
already performs those operations. WP1388 applies that established sequence to
full cleanup, after the active-cell set is empty and the navigator update guard
has been released. It does not change the residency activation policy.

The earlier description of 2.85 MiB free referred to **kernel pages**, not all
reusable application memory. Before the save, the last interior exit logged
19,592,256 free bytes inside libc and 10,854,400 kernel-free bytes. The bounded
heap census exhausted its 16 samples before reload, so post-load heap availability
is unknown. Free heap totals also do not establish the largest allocatable block.
Neither these observations nor the candidate prove the root cause of the physical
New Game/stereo freezes. See `reports/input/wp1388-memory-evidence-v1.json`.

## Change and verification

Only `apps/openmw/mwworld/scene.cpp` changes. Seven bounded memory snapshots mark
begin, cells unloaded, native cache cleared, terrain views cleared, unrefs drained,
resource caches cleared and allocator trimmed. They report both kernel and libc
figures. A final record reports resource counts/bytes, readback release, terrain
view entries, unrefs and trim result. These execute during full cleanup, not in
the frame loop. Failed memory queries are reported; they do not bypass loading
guards. The existing reserved-memory thresholds and distant-object settings stay
unchanged.

The host test compiles the exact original/candidate `Scene::clear` bodies with
modeled cell ownership, cached resources and deferred references. The original
PS3 body reproduces retained caches; the candidate releases owners in order for
populated, empty and repeated cleanup. ASan/UBSan checks pass. Desktop original
and candidate behave identically. These tests do not model GPU synchronization,
the actual number of reclaimed bytes or concurrent preload workers.

The native control reproduces the retained scene object byte-for-byte:
`6e0e52ff0d68b480c41f116ee5f04470fedf98481bd6f921ef515d1c0144e060`.
Candidate object:
`3dc62c6d658519a56ce549511e3e0fb16dd264f361dc7c9684be478fb24557c8`.
Both have the same 887 dependencies; only scene.cpp's bytes change. Four temporarily
overlaid source/header files are restored. One object is rebuilt and 43 retained.
All three link archive controls reproduce their predecessors before replacement.
Finalization verifies 39 original inputs, zero inline savres branches and 585
imports. Scratch link archives are removed by the guarded link tool.

Native identity:
`4605fbdc59bb834e79f835cf815e5f088e2a3d3b6f5566389de9dec69ea63f28`.
Raw ELF:
`0718223df615fcccf0a4c0885c4270e5160e8be7faad09237cc7676e19e159a5`.
The independently checked boot isolation uses fresh profile `OPENMWPS3-W1388`,
private capture suffix `.w1388of` and fresh startup traces, while retaining New
Game w1375, GPU w1374 and wait w1372 traces. Its fixed-length string substitutions
retain all five executable sections. Exact EBOOT identity is recorded in
`reports/input/wp1388-scene-clear-candidate-v1.json`.

The source patch is `overlays/openmw-0.51.0/wp1388-ps3-scene-clear-reclaim.patch`.
Native verification is `reports/renderer/wp1388-scene-clear-native-audit-v1.json`.
The independent audit rehashes 4,845 files; boot isolation verifies 152 string
substitutions and 148 compiled probes without changing executable sections.
The candidate summary reconstructs the patch and six derived link/audit/isolation
tools, checks the motivating closed-run observations, and rehashes the unchanged
WP1385 hardware package. Source and compiled artifacts remain under the existing
rolling diagnostic tree; no game content or saves enter a package.

## Next runtime comparison

Use the exact WP1387 save as a read-only source fixture copied into a private
runtime stage. Compare WP1386 and WP1388 with matching settings and ordinary
menu-driven load/reload. A fresh first load alone is insufficient: the cleanup
must run after a populated world has rendered. Observe nearby scenery before and
after a second load, then inspect the seven memory stages only after closure.
Keep no-live-guest-read discipline and freeze all executable/helper/config inputs
before launch. Do not reuse a chargen-only assessor to claim reload success.

If kernel availability stays low while libc has reusable blocks, investigate
the activation guard's accounting and fragmentation using these measurements.
If memory remains owned, trace the retaining caches/managers. Do not blindly
lower reserves, remove near objects or add distant work to obtain a passing run.
The ordinary long chargen/save route still needs follow-up after the targeted
comparison; this candidate has not been promoted or shipped.

Hardware New Game/stereo freezes, hardware FPS, Move, full content/mod/Lua/TES3MP
requirements, map/menu behavior and later mouse-worded tutorials remain open.
Do not repeat the pending installed engine-log request.

Host session 98034, native compilation 85986, link/finalization 90752 and native
audit/isolation 76293 all exited zero. No RPCS3 process remained, and an independent
ReadWrite/FileShare.Read shared-lock probe acquired and released the lease. No
emulator configuration was changed. Unrelated WP1182 edits and old scratch remain.

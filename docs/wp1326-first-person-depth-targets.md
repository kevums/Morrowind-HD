# WP1326: provisional first-person depth targets

The native renderer now has separate first-person and opaque-depth storage, with
an explicit per-view pass interface. Eight V3 RPCS3 launches pass 40 synthetic
pixel-result rows across mono 720p, frame-packed 720p and side-by-side 1080p.
An earlier mono restoration failure passed on an unchanged rerun; its cause is
unresolved. This checkpoint is **not accepted for production promotion**.
The actual OpenMW `DepthClearCallback` remains unsupported and unmodified.
Hardware delivery stays WP1312 v2.37; no full game executable was built here.

## Target ownership and routing

`NativeFirstPersonTargets` takes the culled camera identity, frame number, view
and target dimensions. The renderer snapshots that view's scene depth before
transparency, clears a separate Z24S8 attachment for hand color, then switches to
the opaque-depth attachment for the hand depth traversal. Color stays in the
existing scene allocation. WP1325's color mask suppresses RGBA writes in that
second traversal. Leaf matrices, alpha test and blend state stay in draw packets.

Each stereo eye retains its own opaque snapshot. Ordered eye traversals share
one temporary first-person depth plane. Missing/duplicate snapshots, mismatched
requests, wrong-eye draws and invalid phase transitions fail. A hand override
accepts WorldLit packets; it rejects UI, terrain, sky and shadow packets. Explicit
restoration, present and shutdown remove the override. Allocation is lazy and
transactional; shutdown waits for outstanding GPU work before freeing storage.

| Profile | Depth target size | Additional depth bytes |
| --- | --- | ---: |
| Mono 720p | 1280 × 720, two planes | 7,372,800 |
| Frame-packed 720p | 1280 × 720, three planes | 11,059,200 |
| SBS 1080p | 960 × 1080, three planes | 12,441,600 |

Pitch aligns to 64 bytes, allocations to 128 bytes, with a 32 MiB ceiling for
this storage. Host arithmetic also covers mono/full-eye 1080p, alignment and
rejected dimensions. These are added allocations, not total renderer memory or
proof that all final modes fit their budgets. Allocation-failure rollback has
source coverage only; no allocator fault injection was performed.

## Probe and evidence

The isolated executable uses the actual native WorldLit backend and target API.
An opaque quad establishes depth; a nearer transparent quad deliberately writes
depth after the snapshot. A half-width hand quad exercises opaque,
alpha-discarded, alpha-blended and aborted-color-pass cases. Different left/right
depths expose eye contamination. A different texture in the zero-color-mask pass
would expose accidental color writes. A subsequent ordinary draw checks scene
depth and channel restoration while retained opaque depth must remain unchanged.

V2/V3 queue the color control copy before the depth traversal and inspect it
after restoration; there is no CPU wait between the two hand passes. Diagnostic
readbacks afterward do wait. Two positions are sampled per eye. These probes do
not measure frame rate or prove full-surface correctness, real weapon geometry,
UI restoration, water interaction, depth scaling or Move input.

V3 native build exec 34812 and its finalizer are terminal zero. Three affected
RSX objects and three entry objects compile sequentially from pinned dependency
closures; two retained RSX objects are verified and reused. The scratch archive's
ordered member comparison occurs at build time, then that archive is deleted.
All 39 protected originals reverify. Each executable has zero inline-savres
branches and three valid import stubs totaling 288 imports.

Native artifacts: `artifacts/diagnostics/wp1326-first-person-probes-v3`.
Finalized EBOOT SHA-256 values:

| Profile | EBOOT SHA-256 |
| --- | --- |
| Mono 720p | `c4ae716c1ceb4290c72a5dd2f6845a00bd757b157329aa750e129d4667500767` |
| Frame-packed 720p | `34a64ef219657d192e9419897677bee4c11b48a0417b1428ebdd5a294772d4fd` |
| SBS 1080p | `e5acf82f844e5299b6417c8ad0fc02e9a485a6fb44bb59eeb4c520d6396b6415` |

Final closed runs under `reports/runtime/`:

- `wp1326-first-person-mono-rpcs3-0004`, then `0006` through `0010`: six launches,
  four scenarios each; all pass.
- `wp1326-first-person-framepacked-rpcs3-0003`: eight rows; passes both eyes.
- `wp1326-first-person-sbs-rpcs3-0002`: eight rows; passes both eyes.

The analyzer independently checks raw depth ordering, colors, later depth,
retained opaque samples, identities, log markers and restored settings.
`reports/renderer/wp1326-first-person-probe-verification.json` records 841
retained files rehashed and all 40 final rows verified. Its verification pass
does not set the separate production-promotion flag.

## Failures retained

V1 mono `0001` failed opaque depth with RPCS3 Read Depth Buffer=false. The same
EBOOT in `0002` passed all four scenarios with that single configuration field
changed to true. The pinned emulator's new depth-surface initialization clears
memory when this option is disabled. This supports an emulator configuration
explanation for the copy failure; it does not establish physical PS3 behavior.
[RPCS3 2dc6cf01 surface initialization](https://github.com/RPCS3/rpcs3/blob/2dc6cf01/rpcs3/Emu/RSX/VK/VKRenderTargets.cpp#L809).

V1 frame-packed `0001` reached video mode 0x81 but the probe supplied a full-width
logical viewport. The existing router expects an engine half-width viewport and
expands it to the eye target. V2 fixes only the probe's producer dimensions. Its
frame-packed `0002` and SBS `0001` runs pass all eight rows each.

The frame-packed `0001` runner also encountered an exiting process whose path
was unavailable in its final guard. Collection was recovered only after a fresh
stopped-executable guard; CLOSED logs and all three original files were restored.
`collection-recovery.json` retains that harness failure. The runner now waits and
disposes its owned process handle before checking for executable conflicts.

V2 mono `0003` passed hand color and depth but failed ordinary-draw restoration.
The unchanged executable and configuration passed in `0005`. V3 adds the raw
ordinary-depth and retained-opaque values; it does not contain a causal fix.
Six successful V3 mono launches do not erase the V2 failure. Async shader
interpretation and readback timing remain hypotheses, not established causes.

Every completed run restores the selected emulator's original configuration and
logs. Only stopped copies were inspected. The unrelated emulator was untouched.

## Remaining integration

WP1327 now proves a fixed-source depth readback failure and adds independent GPU
depth tests. Its stronger rejected-then-visible ordinary-draw control still fails
in mono and both stereo profiles. Resolve that observation without assuming it
has the same cause as the depth reader. See
[WP1327 controls and open restoration gate](wp1327-depth-readback-and-restoration.md).
Preserve the negative evidence and avoid per-frame CPU waits without a demonstrated
need. Physical hardware behavior remains a separate validation requirement.

Then add the native opaque producer at the actual transparent-bin boundary and
the two-pass first-person extraction contract, using the complete native overlay
chain. Keep the original `DepthClearCallback` rejection until that route is
available. The actual stereo source viewport is a logical half-width; the target
request must identify the full physical eye dimensions separately. Preserve
culled matrices, inherited state, source pass order and unconditional restoration.
Test held hands/weapons against nearby walls and water, then fixed UI and both
eyes. Opaque-depth texture consumers and optional postprocessing remain open.

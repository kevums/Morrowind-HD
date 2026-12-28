# WP1327: depth readback isolated; restoration acceptance remains open

Follow-up: [WP1328](wp1328-gpu-color-visibility.md) reproduces the stale raw color
copy without first-person passes and independently confirms the sampled hand
color/restoration on the GPU. The historical failures below remain unchanged.

This checkpoint adds independent GPU depth checks and exposes a stronger
ordinary-draw restoration failure. **All three final V7 probes fail overall.**
Their 244 individual depth-test observations and five deliberate depth-clear
negative controls pass, but their 20 restored-binding controls fail the visible
draw. The port must not promote this target path based on the depth-only results.
The actual OpenMW first-person callback is still unsupported. WP1312 v2.37 remains
the hardware package, with physical controller timeout recovery still pending.

Only `RsxRenderDevice::runFirstPersonDepthProbe()` changes in the renderer here.
The production target API, depth copies, ordinary pipelines and synchronization
are unchanged from `77f32c76`. There is no full-game build or performance claim.

## What the new controls establish

The original WP1326 V3 executable reproduces its intermittent failure on launch
eight of a bounded 12-launch batch. Hand-depth readback equals the immediately
preceding main-depth pair. The runner stops at that failure; it does not retry
until green. Legacy synchronous shader compilation also fails and is not adopted.

V1 compares each observation after the existing backend label with a later full
`rsxFinish` reference. No copy or draw occurs between those observations. Twelve
mono launches produce 384 paired observations with no change after the extra
fence. This does not establish a fence fix.

V2 repeatedly copies three fixed depth planes without draws, clears, target
changes or source writes between copies. At copy 13, the main-depth readback is
the preceding opaque plane's pair. The later full reference leaves it wrong.
V3 frame-packed reproduces a fixed-source readback mismatch while all 84 of its
independent GPU depth observations pass in that same run. The depth image-copy
readback path is therefore unreliable in this RPCS3 setup. A mismatch is not
sufficient evidence that the underlying depth plane is wrong.

The independent oracle binds each depth plane read-only, draws at known depths,
and reads **color** through the separate raw transfer helper. It tests the main,
private hand and opaque planes, including the left opaque plane after rendering
the right eye. V4 adds main-depth tests before the ordinary draw can overwrite
it. Deliberately clearing main depth after the positive tests must turn a known
rejection into two visible green samples; all five final negative controls do.
Two locations per eye are sampled, not the entire surface.

## The stronger failure must stay visible

V4 mono's ordinary color read is the preceding oracle background, although the
raw ordinary depth is nearer and the subsequent GPU depth tests pass. The two
V4 stereo runs pass this ordinary-color check. Preserving the optional mono A8
format in V5, using legacy shader compilation, enabling Read Color Buffers, and
removing the redundant scene rebind in V6 do not repair the mono color result.
The format hypothesis was not established; the primary-alpha sentinel was not
observed in these probe logs.

V7 checks the actual restored binding **before** an oracle can explicitly bind
the correct scene. A quad at depth .35/.40 should be rejected by scene depth
.30/.35; its unchanged color samples pass. A nearer quad at .10/.15 must then
write two brown color samples, with depth writes still disabled. Instead, its
readback retains the previous hand/transparent colors in every final scenario
and eye. The later ordinary draw after the oracle also reads as the background.
This visible-draw failure occurs in all three V7 profiles. The aggregate probe
result is correctly zero; the individual depth observations do not erase it.

It is unresolved whether those color observations reflect a GPU draw/state
failure, raw color-transfer visibility, or another diagnostic interaction.
The earlier fixed-depth experiment proves a depth reader problem; it does not
prove this color failure has the same cause. Likewise, an unchanged rejected
draw alone does not prove restoration if a subsequent visible draw cannot be
observed. No production wait, shader-mode workaround or rendering fix is claimed.

## Final retained results

Artifacts are under `artifacts/diagnostics/wp1327-readback-audit-v7`. The existing
WP1326 builder, finalizer and entry point are reused; their helper labels and SFO
title still say WP1326. These are standalone probes, not installable game updates.

| Profile | Closed run suffix | Depth observations | Restored-binding controls | Overall |
| --- | --- | ---: | ---: | --- |
| Mono 720p | `mono-0005` | 44 pass | 4 fail | Fail |
| Frame-packed 720p | `framepacked-0005` | 100 pass | 8 fail | Fail |
| SBS 1080p | `sbs-0005` | 100 pass | 8 fail | Fail |

The full run prefix is `reports/runtime/wp1327-depth-gpu-`. Mono also fails fixed
depth copy 5. Each stereo run performs 768 fixed copies without a mismatch; that
does not erase the earlier stereo mismatch. The final extra-reference checks
observe no changes after the additional fence: 86 mono and 186 per stereo run.

| Profile | EBOOT SHA-256 |
| --- | --- |
| Mono | `05153a77cf6d3c365af487055d33a5e78e058fbcb098779d4e72a0d245c9c1d2` |
| Frame-packed | `2bf601e636f93221d693bce1c0eb45e55c124855bc8714afb692c2cbef62d246` |
| SBS | `4e0eeee88d185718f55dbffec1b4df177f6f79788ee24940bdfc390cb070c6e5` |

Native builds compile three RSX units and three entry points sequentially, with
two verified retained RSX units. The isolated archive is compared at build time
and deleted. All 39 protected originals reverify. Final executables contain no
inline-savres branches and retain 288 valid imports. No native compile/link
overlaps a selected RPCS3 run. Selected configuration and logs restore after each
run, and only closed copies are inspected.

`tools/analyze_first_person_depth_oracle_wp1327.py` independently derives masks
from numeric depth comparisons, decodes observed colors, checks both eye orders,
requires negative controls, recomputes the failed restoration results, and keeps
aggregate failures separate. Its evidence report rehashes 891 retained files,
including current source/dependency closure, objects, binaries and protected
originals. `verification_passed` means the evidence audit passed; target,
restoration, raw-readback and production-promotion acceptance flags remain false.
Earlier variants are retained as controls; only V7 has a current-source closure.

The eight host checks use closed observations and deliberate mutations to ensure
that fabricated green reports, missing retained-eye rows, depth writes, unknown
colors and ineffective negative controls are rejected, and that V7's actual
failure cannot be promoted. The raw logs and binaries remain outside Git; the
source manifests and compact verification report are tracked.

## Next work

Reduce the visible-draw failure to a rejected-then-visible ordinary draw sequence
without first-person target switches. Keep depth writes and readback timing as
explicit controls. Use an independent GPU color consumer or a controlled copy
experiment to distinguish draw failure from raw color-transfer visibility.
Do not assume more CPU waits or a color clear is an acceptable production fix.

The actual transparent-boundary opaque producer and two-pass hand extraction
still need implementation and acceptance. Preserve the original callback
rejection until that full route is available; preserve culled matrices, inherited
state, logical versus physical eye dimensions, and unconditional restoration.
After acceptance, test real hands/weapons against nearby walls and water, then
fixed UI and stereo. Distant paging and physical frame-rate targets remain later
gates under the owner's nearby-rendering priority.

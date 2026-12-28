# WP1328: GPU color confirms the sampled hand-target behavior

The restoration failure observed in WP1327 is reproduced as a stale **raw color
readback** in a reduced ordinary-draw sequence. The GPU retains the expected new
color. An independent texture consumer now verifies the synthetic first-person
color passes and restoration in mono 720p, frame-packed 720p and SBS 1080p.
Production rendering and synchronization are unchanged. The actual OpenMW hand
callback still requires integration; no full-game or hardware acceptance is made.
Hardware delivery stays WP1312 v2.37, with the physical timeout-reconnect check
still pending.

## Controlled separation of drawing from readback

V1 draws brown at depth .5, rejects green at .75, then accepts green at .25.
It varies the number of draws, depth writes on the later draws, and whether raw
readbacks occur between draws. No first-person target API is used in V1.

With no intermediate readbacks, the final raw copy and GPU texture sample agree.
With intermediate readbacks, cases 8 and 11 retain brown in the raw copy even
after the visible green draw. A GPU texture consumer simultaneously samples
green from that same source into a separate target. Rereading the source after
the consumer still returns brown. Both depth-write settings reproduce this in
mono and each stereo eye. V1 has 60 passing GPU color cases and 10 stale raw-copy
cases across the three profiles.

The consumer uses the existing textured composition pipeline and a separate
64x64 target. It runs only after the producer's last draw, so it cannot repair the
producer's state before that draw. Its own target is read with the same raw
helper. Brown and green controls calibrate the consumer; it cannot pass by always
returning one color. No source-color clear or source write occurs between the
initial raw observation, GPU consumer and final raw observation.

This establishes a raw-transfer visibility problem for the selected RPCS3 build
and settings. It does not establish its internal cause or physical PS3 behavior.
It also does not repair the separate depth image-copy reader failure from WP1327.

## First-person controls

V2 retains the 12 ordinary cases and adds 24 first-person cases plus one deliberate
bad-depth control per view. The actual production target API snapshots opaque
depth before transparency, draws hand color using private depth, accumulates
hand depth with RGBA writes disabled, and restores the scene. Cases cover opaque,
alpha-discarded, alpha-blended and aborted depth passes.

For each scenario, the probe checks the final hand color, a subsequent rejected
ordinary draw, and a subsequent visible ordinary draw. Depth writes on those
ordinary restoration draws are disabled. The target is not explicitly rebound
before either restoration draw. Expected left/right colors and their alpha
blends are derived independently by the host analyzer, allowing one RGB least
significant bit only for blend quantization.

The negative case deliberately clears the restored scene depth before the draw
that should be rejected. The GPU consumer must observe the resulting wrong brown
color instead of the nominal hand/transparent pair. All five negative controls
are detected across the three profiles.

Each case and eye uses a fresh frame. The GPU consumer runs afterward and adds
32 KiB of diagnostic storage. No CPU wait is inserted between the hand color and
depth passes. These are synthetic tests at two sample locations per eye; the
earlier WP1327 depth oracle separately covers retained left opaque depth after
the right eye. Real hands, weapons, water interactions and fixed UI still need
full-game evidence.

| V2 profile | Positive GPU color cases | Detected negative controls | Stale raw-copy cases |
| --- | ---: | ---: | ---: |
| Mono 720p | 36 | 1 | 6 |
| Frame-packed 720p | 72 | 2 | 12 |
| SBS 1080p | 72 | 2 | 12 |

All 180 positive GPU cases pass, including 120 first-person cases. Raw-copy
failures remain in cases 8, 11, 26, 29, 32 and 35 per view. **All three combined
executables still return failure for the raw-copy gate.** The GPU result is
accepted separately; the old failures and the current raw failures are retained.

## Reproduction and identity

V2 native artifacts: `artifacts/diagnostics/wp1328-color-visibility-v2`.
Source pins: `reports/renderer/wp1328-color-visibility-source-manifest-v2.json`.
Closed runs: `reports/runtime/wp1328-color-mono-0002`,
`wp1328-color-framepacked-0002` and `wp1328-color-sbs-0002`.
The corresponding `0001` runs retain the V1 ordinary-only controls.

| Profile | V2 EBOOT SHA-256 |
| --- | --- |
| Mono | `f6ba67efa75f82895f8f00fb8c0f2d95786e098f3f52f8908029a6074d33be26` |
| Frame-packed | `d3c9bacba10ff62f6f12c4fd07f28fbe2c9ca6a4792a6b2285e8eb4ef041a143` |
| SBS | `acefed091db3ad903d8aedfb348256ff1ff0e0996f8d3f4b53b2dfbe83b1f068` |

The existing builder now accepts `--probe-kind color-visibility`; its default
remains the depth-target entry. The runner uses `-ProbeKind ColorVisibility`
with `-ColorCases 37` for V2 and the default 12 cases for V1. Both use
`-ReadDepthBuffer`; Write Depth Buffer and Read Color Buffers remain false,
Write Color Buffers is true, and shader mode remains Async Recompiler with Shader
Interpreter. The helper labels and SFO still identify WP1326. These standalone
probe binaries are not new game packages.

Three RSX units and three entry points compile sequentially, with verified
retained dependencies and two reused RSX objects. The scratch archive is checked
at build time and deleted. All 39 protected originals reverify; each executable
has zero inline-savres branches and 288 valid imports. No compiler overlaps a
selected emulator run. The selected configuration/logs restore after every run;
only closed copies are inspected.

`tools/audit_color_visibility_wp1328.py` rehashes 849 retained files, independently
derives colors and failure flags, checks every case/eye, validates negative
controls, and pins the earlier depth evidence. The report is
`reports/renderer/wp1328-color-visibility-verification.json`. Seven host checks
challenge stale GPU/raw values, fabricated expected colors, missing eyes,
inflated tolerances and ineffective negative controls. Production source outside
the added diagnostic method/declaration is unchanged from `7a02c01f`, including
the original WP1327 depth probe and all target methods.

## Next integration gate

The sampled native color/depth target behavior now has independent GPU evidence
supporting engine integration. Keep raw readers marked unreliable; do not add
per-frame waits or a GPU witness copy to production to make diagnostics green.

Implement the opaque producer at the actual transparent-bin boundary and the
two-pass first-person extraction. Resolve physical target dimensions through the
renderer rather than guessing from the engine's logical half-width viewport.
Use the actual camera/frame/eye identity, preserve inherited state and culled
matrices, and restore state on failure. The PS3 transparent callback currently
uses the WP1315 single-traversal overlay; its native snapshot behavior needs an
explicit additional contract. The hand callback cannot be treated as a single
ordinary traversal. Account for dynamic-leaf completion across two passes and
keep optional transparent postprocessing separate from the required snapshot.
Actual callback and full-game acceptance remain open.

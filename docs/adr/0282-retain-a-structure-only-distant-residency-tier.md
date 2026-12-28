# ADR 0282: Retain a structure-only distant residency tier

## Decision

Accept the sentinel-gated WP1118 structure-only distant residency policy as the
bounded successor to WP1117's broad scenery experiment. Keep the ordinary
2,048-unit mixed-detail radius. After chargen resumes, the diagnostic tier may
retain selected exterior structures and non-marker doors to 4,096 units, with
a 4,608-unit retirement radius, a target of 152 residents, eight activations
per update, and a 12 MiB pre-activation memory floor for distant candidates.

Do not promote this diagnostic to a hardware package or claim broad-world
completion. Release-default behavior remains unchanged when the WP1118
sentinel is absent.

## Evidence

The accepted same-EBOOT RPCS3 pair is:

- `reports/runtime/wp1118-base-morrowind-distant-structure-control-v4-rpcs3-0001`
- `reports/runtime/wp1118-base-morrowind-distant-structure-tier-v4-rpcs3-0002`

Both runs use EBOOT SHA-256
`0971280b887045376e4922d012a8da862d2364090f17baa54ed0e8e377bada15`,
load only `Morrowind.esm`, reach native world presentation and 1280x720
readback, follow the normal single-player cabin/dock/chargen route, and report
zero fatal, Cell ENOMEM, or `std::bad_alloc` events.

The control panorama contains 5,777 exact pale pixels in the through-town gap.
The refined panorama contains zero and places 7,904 neutral structure pixels
in the measured region. The refined run activates 56 references beyond 2,048
units, including `ex_nord_house_01`, while admitting no distant foliage,
terrain, furniture, lights, `ex_nord_rock_` statics, invisible `PrisonMarker`,
or actor. The lowest memory reading before any distant activation is
16,162,816 bytes, above the 12 MiB floor.

The control reaches 128 exterior residents and averages 37.26 simulated FPS.
The refined run reaches 171 residents and averages 38.60 simulated FPS. The
small positive delta is treated as run-to-run variance, not an optimization
claim; importantly, this paired sample shows no measurable frame-rate loss.

## Rejected binary iteration

The first WP1118 executable added one PPC64 function descriptor. RPCS3 then
partitioned it into a malformed multi-million-function PPU module, consumed
roughly 24-25 GiB of host memory, and stalled at a grey screen. Re-running the
exact WP1117 EBOOT after the Codex/app restart loaded the world normally, so
the restart, owned game data, and RPCS3 environment were not the cause.

WP1118 was refactored to reuse the existing wide-horizon mode function and
preserve the known-good `.opd` size of `0x280578`. The accepted v4 image enters
guest code normally and retains that exact descriptor size. Failed v1 evidence
remains preserved for regression history.

## Evidence boundary

This is RPCS3 implementation evidence only. It does not establish physical PS3
behavior, a complete Morrowind world, or a completed single-player
start-to-visible-world gate. The TES3MP start-to-visible-world gate remains a
separate open gate over the shared engine infrastructure. No WP1118 hardware
package is created or requested.

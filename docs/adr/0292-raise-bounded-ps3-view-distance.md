# ADR 0292: Raise the bounded PS3 view distance to 3072

- Status: Accepted
- Date: 2026-08-30
- Work package: WP-1128

## Context

The post-cabin PS3 view was repeatedly described as a grey or blank world. RPCS3 evidence showed that this was not a boot failure: sky, ship, water, foreground terrain, rope, and a dock post rendered, while the horizon remained a pale fog-colored band.

WP1128 traced one exact `flora_bc_tree_02` reference (`refnum 266883`) from OpenMW scene insertion through the native RSX bridge. It was inserted once, rejected zero times, and produced 512 captured successful native-submission events. The existing clip census showed its two native submeshes had valid positive perspective depth but zero vertices inside the 2048-unit clip volume in the control run. The PS3 profile explicitly set `viewing distance = 2048`; the captured fog end and projection far plane matched that bound.

## Decision

Use `viewing distance = 3072` as the future PS3 boot-floor default.

The 3072 candidate reuses the exact same EBOOT and content as the 2048 control. It changes 471,566 pixels in the deterministic post-door frame and reduces pale-band-classified pixels from 110,444 to 60,281. Rocks, ground cover, and more terrain become visible beyond the bridge. Capture-time free memory is 9,871,360 bytes, all 121 audited near references and all 38 audited camera-facing far references are resident, and RPCS3 reports no fatal line, `CELL_ENOMEM`, or `std::bad_alloc`. Average simulated FPS is 38.69.

Do not promote 4096 yet. It exposes more scenery but lowers capture headroom to 8,691,712 bytes and reveals unresolved clipped/fragmented tree-canopy and rigging output. A pressure-retirement experiment was rejected because retirement did not recover the measured late-session deficit.

## Verification

The formal verifier passes all 20 checks. All 33 compiled host tests pass after rebuilding the live OSG bridge and resource-lowering suites from the current source, and the 24 focused Python regression tests pass.

## Consequences

Future PS3 stages start with a materially less blank exterior at modest cost. The pale horizon beyond the bounded far plane and fragmented distant canopy/rigging remain explicit renderer gaps. This decision is RPCS3 implementation evidence only; it creates no hardware package and does not complete either the single-player or TES3MP start-to-visible-world hardware gate.

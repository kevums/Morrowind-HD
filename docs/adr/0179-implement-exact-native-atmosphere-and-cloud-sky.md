# ADR 0179: Implement exact native atmosphere and cloud sky

- Status: accepted RPCS3 implementation evidence
- Date: 2026-08-25
- Work package: WP-1000
- Production behavior changed: yes

## Context

WP999 reduced the live exterior sky to two unique geometry contracts using one
exact OpenMW program hash. The atmosphere is pass 0 with a 1x1 texture and no
UV array; clouds are pass 2 with a 512x512 texture and per-vertex UVs. Both
require source-alpha blending, `LEQUAL` depth testing, and disabled depth
writes. The finite shader pack did not map the hash, so neither draw could
reach the native RSX backend.

## Decision

Add `ProgramId::Sky` without renumbering existing programs and map only hash
`3d675dd734cb156d2489dc298242ae03b8a4bcd79fc1f835850152bcef28c47a`.
Compile tracked Cg vertex and fragment sources for the captured atmosphere and
cloud active paths. Extract pass 0 and pass 2 plus the finite cloud opacity,
preserve the exact alpha/depth contract, and synthesize constant `(0,0)` UVs
only for pass 0 with its 1x1 texture. All other sky passes and non-sky missing-
UV draws remain fail-closed.

Give the RSX backend a dedicated sky allocation, reflection, state-binding,
and draw path. Route it through the existing mono/stereo eye submission logic.
Use a release-disabled WP1000 trace after the backend returns success so the
runtime record distinguishes extraction from an accepted native submission.

## Result

The offline pack contains 9 programs and 16 artifacts (27744 embedded bytes),
rejects an unknown permutation, and initializes the native backend in RPCS3.
All 33 compiled host tests pass, including the three focused OSG suites, and
all 15 focused Python evidence/shader tests pass.

The accepted owner-content route completes the ordinary DualShock 3 door
activation from `Unknown Shipwreck, Cabin` to exterior grid `(16,4)` in
231.352 seconds. It records 11 post-transition world draws, 682182 nonblack
world-region pixels, no fatal line, and no Cell ENOMEM. The formal verifier
passes 11/11 gates. The live 32-vertex atmosphere packet (pass 0) and
65-vertex cloud packet (pass 2) both preserve the captured geometry, texture,
blend, and depth contracts and return success from the production RSX backend.

## Consequence

WP1000 proves exact finite mapping, lowering, and successful native submission
in RPCS3. It does not prove that the sky contributes correct pixels or that the
overall exterior image is correct. WP1001 should make a paired, same-build sky
enabled/suppressed readback comparison and classify the sky-region pixel
contribution before considering a hardware package.

RPCS3 remains implementation evidence only. WP1000 creates no hardware package
or test request. Single-player and TES3MP keep separate physical start-to-
visible-world gates over their shared renderer infrastructure.

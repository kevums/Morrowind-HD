# ADR 0227: Compact PS3 quaternion keys repair exterior actor submission

- Status: accepted emulator implementation repair
- Date: 2026-08-26
- Work package: WP-1048
- Production target behavior changed: yes, PS3 key storage only

## Context

WP1047 proved that the exterior-confirmed TES3MP actor failed while reserving
4,994 linear quaternion keys. The existing PS3 specialization had already
removed unused quaternion tangents, but `osg::Quat` stores four 64-bit values.
Together with the 32-bit key time, alignment made each vector element 40 bytes
and the reserve requested 199,760 contiguous bytes.

Morrowind NIF quaternion components are four IEEE-754 binary32 values. OpenMW's
NIF reader temporarily widens them into `osg::Quat`; retaining all four values
as binary64 inside every parsed key adds no source precision.

## Decision

On PSL1GHT only, store each quaternion key as four binary32 components and
convert to `osg::Quat` when the controller consumes it. Compile-time assertions
pin the compact quaternion to 16 bytes and the time-plus-quaternion vector
element to 20 bytes. Key count, ordering, interpolation type, and all four NIF
components remain unchanged.

For the previously failing record this changes the vector payload from 199,760
to 99,880 bytes, a 50 percent reduction. The Cell build and canonical SELF link
pass with all 640 imports present.

Accept both exterior-confirmed static-interpreter transcripts, `0001` and
`0002`. In each run:

- all owner-supplied GOTY masters reach the visible-world gate;
- the peer is published only after the local player reaches exterior cell
  `(16, 4)`;
- the remote actor submits 21 initial and 21 updated native RSX draws;
- animation and dynamic-stat updates apply;
- disconnect deletes the actor and leaves zero tracked peers;
- no `std::bad_alloc` or failed-render line occurs;
- the traced NIF parser completes and never falls below 4,694,016 available
  bytes;
- the existing TES3MP server remains alive.

The low-memory WP1047 observer emits no record because available memory never
crosses its 1 MiB activation threshold. This is expected and independently
corroborated by the always-enabled outer NIF parse trace and the complete actor
lifecycle/render gates.

## Consequence

The current RPCS3 image repairs exterior actor native submission. It does not
prove that the actor is visible in captured pixels, that a sustained TES3MP
session works, or that either mode starts to a visible world on physical PS3.

WP1049 will remove the accumulated diagnostic observers while retaining compact
quaternion keys, repeat the exterior TES3MP gate, and separately regress the
single-player visible-world path. No hardware package or hardware test is
requested before those emulator questions are answered.

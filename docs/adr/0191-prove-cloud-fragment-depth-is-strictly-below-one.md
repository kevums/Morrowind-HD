# ADR 0191: Prove cloud fragment depth is strictly below one

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-1012
- Production behavior changed: no

## Context

WP1011 proved that cloud `WPOS.z` is normalized near 1.0, but its 8-bit direct
encoding could not distinguish equality from a small positive overshoot.

## Decision

Retain the exact pass-2 geometry and MVP. Encode `WPOS.z` with three centered
channels: a 100x red range above 0.99, a 4096x green range centered at 1.0, and
a 262144x blue range centered at 1.0. Keep depth, culling, and blending disabled
only for this release-disabled diagnostic draw.

All 385,785 changed fragments have green and blue equal to zero. Red spans
every integer from 203 through 242. This places the sampled fragment depth
strictly below 1.0, approximately `0.99796..0.99949` at red-channel precision.
Equality and a positive overshoot are ruled out.

## Consequence

The live fragment depth should pass source `LEQUAL` against the fully max-clear
surface proved by WP1010. The next causal diagnostic must hold the packet and
surface fixed while testing the RSX comparison functions in separate atlas
regions. No production compare change is authorized until that lattice is
measured.

RPCS3 remains implementation evidence only. WP1012 creates no hardware package
or hardware-test request.

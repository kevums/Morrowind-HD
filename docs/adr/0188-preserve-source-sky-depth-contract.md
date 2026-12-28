# ADR 0188: Preserve the source sky depth contract

- Status: accepted static/runtime audit
- Date: 2026-08-25
- Work package: WP-1009
- Production behavior changed: no

## Context

WP1008 proved that disabling depth exposes cloud pixels. That alone does not
show that depth should be disabled in production.

## Decision

Treat the desktop OpenMW sky state as authoritative until a more specific
platform constraint is proved. The sky root installs `SceneUtil::AutoDepth` with
its default `LEQUAL`, range `[0,1]`, and write mask disabled. The live PS3 cloud
packet independently reports depth test enabled, depth write disabled, and
compare value 1 (`LessOrEqual`). The main PS3 frame clears its Z24S8 surface to
maximum depth, observed as `ffffff00` in the accepted readback.

Do not adopt unconditional sky depth disable. Also do not change compare
direction on the basis of the default `reverse z = true`: live packet lowering
and projected cloud NDC values establish that this route is using the standard
LEQUAL contract, not a reversed GEQUAL packet.

## Consequence

The remaining contradiction is measurable: a standard LEQUAL cloud depth in
front of a max-clear sample should pass, but RPCS3 shows that it does not. The
next diagnostic must capture the depth surface immediately before cloud pass 2
and compare covered-region depth samples against CPU-projected cloud depth. It
must distinguish prior depth writes from RSX/GPU depth-coordinate mismatch.

RPCS3 remains implementation evidence only. WP1009 creates no hardware package
or request.

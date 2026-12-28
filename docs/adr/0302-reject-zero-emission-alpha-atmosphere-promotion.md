# ADR 0302: Reject the zero-emission-alpha atmosphere promotion

## Status

Rejected by RPCS3 implementation evidence. It is not promoted and has no physical PS3 claim.

## Context

WP1139 restored the expected atmosphere-to-fog gradient by using the sky dome's vertex alpha. WP1140 attempted to promote the literal shader expression inherited from the upstream fixed-function contract, `materialEmission.a * passColor.a`, without an enable sentinel.

## Decision

Reject WP1140. The no-sentinel image traverses the ordinary single-player route and retains all 469 world draws, but the entire clean sky crop becomes exact fog clear `(245,235,224)`. All eleven sampled sky heights are that same color. This output is consistent with an effective zero `materialEmission.a` in the current PS3 sky packet, so multiplying it into the authored vertex alpha erases the atmosphere.

The zero seam is not a success: it is achieved by replacing the whole sky with the destination clear. WP1139 independently proves that the pass-color alpha alone produces 209 gradient colors and reaches the same clear continuously. WP1141 should normalize atmosphere material alpha to one on the PS3 lowering path and promote that already-proven vertex-alpha fade.

## Evidence boundary

The frame still contains terrain, ship, tree, rocks, water, foliage, dock, and rope geometry. This is a sky-material classification, not a blank-world or missing-environment result. It is RPCS3-only and does not complete the physical single-player or parked TES3MP gates.

# ADR 0176: Correct the zero-sky census to three bridge rejections

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-997
- Production behavior changed: no

## Context

WP996 proved the exterior sky is created, populated, enabled, and visible to the
active mono/left/right camera masks. The older WP967 one-shot census still said
zero sky leaves, leaving ambiguity between missing cull output, a separate sky
callback invocation, and a timing-sensitive census snapshot.

## Decision

Behind release-disabled sentinel `wp997-render-bin-invocations.enabled`, record
every native draw callback's root bin, direct and state-graph leaves, child-bin
topology/callback identity, and per-invocation environment extraction. Do not
change OSG state, callback routing, content, rendering, camera, masks, or
collision.

## Result

RPCS3 records 3478 ordered callback invocations and completes the ordinary
exterior route in 365.909 seconds with no fatal line or Cell ENOMEM. Every
callback root is bin 0. Invocations 1-148 contain no sky child. At invocation
149, a child bin `-1` using the same native callback appears with three sky
leaves. The following 3330 invocations consistently contain all three leaves.

Every one of those invocations reports three sky rejections and zero emitted
sky draws. Terrain and ordinary world draws continue, so this is not a general
callback or frame abort. WP967's zero-sky census was emitted from the earlier
terrain-containing snapshot before invocation 149; it is not a complete
exterior sky census. The formal verifier passes 13/13 gates.

## Consequence

The first proven missing-sky boundary is bridge extraction, not lifecycle,
masks, OSG cull output, render-bin inheritance, or separate callback routing.
WP998 will record the ordered `RejectReason` for each of the three leaves before
any geometry, texture, program, blend/depth, or resource repair is attempted.

RPCS3 remains implementation evidence only. WP997 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates; TES3MP additionally retains its session/network gate.

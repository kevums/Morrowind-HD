# ADR 0175: Narrow the zero-sky census to native render-bin invocation topology

- Status: accepted RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-996
- Production behavior changed: no

## Context

WP995 forced the sky parent to override descendant render-bin details, but the
WP967 environment census still recorded zero sky leaves. That did not prove
whether the live sky subtree was uncreated, disabled, empty, detached, or
excluded by the active camera masks.

## Decision

Behind release-disabled sentinel `wp996-sky-lifecycle.enabled`, trace the sky
constructor, `create`, `setEnabled`, and first enabled update. Record subtree
child counts and node masks plus the main camera mono, left, and right cull
masks. Keep WP994's collision repair, disable WP995's diagnostic override, and
reuse the ordinary controller-driven cabin-to-exterior route and WP967 census.
Do not mutate content, camera state, masks, sky assets, render state, shaders,
or collision.

## Result

RPCS3 reaches exterior grid `(16,4)` in 366.905 seconds with 11 post-transition
world draws, 682180 nonblack world-region pixels, no fatal line, and no Cell
ENOMEM. The durable trace and TTY contain the same 300 ordered records.

At sequences 296-300, `setEnabled(true)` calls `create`, creation finishes, the
sky becomes enabled, and its first enabled update runs. The final state has six
early-sky children, one sky child, one root child, sky masks `0x20`, and camera
mono/left/right masks `0xffffff7e`, all of which include the sky bit. The WP967
census still records zero for every sky counter while terrain remains 16 base
and 33 blend submissions. The formal verifier passes 13/13 gates.

## Consequence

Uncreated, disabled, empty/detached, and simple node/camera-mask explanations
are rejected. Do not change sky material, blend/depth state, shader mapping, or
resource lowering yet. WP997 will record every native render-bin callback
invocation and its bin topology/per-invocation extraction, because WP967 reports
one extraction snapshot and cannot by itself distinguish absent cull leaves
from leaves isolated in another callback invocation.

RPCS3 remains implementation evidence only. WP996 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates; TES3MP additionally retains its session/network gate.

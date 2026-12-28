# ADR 0174: Reject sky child render-bin override as the zero-leaf cause

- Status: accepted negative RPCS3 diagnostic
- Date: 2026-08-25
- Work package: WP-995
- Production behavior changed: no

## Context

WP994 repaired shipwreck collision support and moved the production camera from
terrain Z -83.133606 to shipwreck-supported Z 331.934204. Its RPCS3 frame shows
actual deck, railing, and nearby rock geometry, but the sky is only a pale clear
color. The existing WP967 environment census reports 16 terrain-base and 33
terrain-blend submissions but no sky leaves, rejections, emissions, or resource
visits.

The PS3 sky parent selects bin `-1` and `OpenMWPS3WorldBin`, while NIF child
materials may select their own sorted render bins. OSG supports
`OVERRIDE_RENDERBIN_DETAILS`, so inherited child-bin replacement was a bounded,
independently testable explanation for the zero-leaf census.

## Decision

Behind release-disabled sentinel `wp995-sky-bin-override.enabled`, set the sky
parent render-bin mode to `OVERRIDE_RENDERBIN_DETAILS`. Retain the existing
`USE_RENDERBIN_DETAILS` path when the sentinel is absent. Enable the existing
WP967 combined sky/terrain census and keep WP994's production collision repair.
Do not alter sky assets, materials, shaders, blend/depth state, cull masks,
weather, camera, content, or collision.

Accept this work package as observation-only regardless of whether sky leaves
appear. If they appear, classify the first extraction/resource rejection. If
they remain zero, reject child render-bin replacement and trace sky creation,
enablement, node masks, population, and camera cull mask next.

## Result

RPCS3 records one active override marker with native route 1 and render-bin mode
2 (`OVERRIDE_RENDERBIN_DETAILS`). The ordinary controller route still reaches
grid `(16,4)` in 363.905 seconds with 11 post-transition world draws, 683526
nonblack world-region pixels, no fatal line, and no cell ENOMEM.

The census remains exactly zero for all six sky counters: leaves, rejections,
emissions, resource visits, submissions, and last rejection. Terrain remains
regression-free at 16/16 base and 33/33 blend emissions/submissions. The formal
verifier passes all 10 gates and classifies the result as
`override_renderbin_details_does_not_reach_sky_leaves`.

## Consequence

Child render-bin replacement is not the observed zero-sky-leaf boundary and the
override is not adopted. WP996 will add a release-disabled sky lifecycle trace
covering constructor, `setEnabled`, `create`, first enabled update, sky subtree
child counts/node masks, and main camera mono/left/right cull masks. That trace
must distinguish an uncreated/disabled/empty subtree from cull exclusion before
any sky material or native blend work.

RPCS3 remains implementation evidence only. WP995 creates no hardware package
or request. Single-player and TES3MP retain separate physical start-to-visible-
world gates; TES3MP additionally retains its session/network gate.

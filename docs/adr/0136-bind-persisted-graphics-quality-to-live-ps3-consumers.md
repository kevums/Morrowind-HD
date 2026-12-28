# ADR 0136: Bind persisted graphics quality to live PS3 consumers

## Status

Accepted on 2026-08-23 for WP-957.

## Context

The product audit left `REQ-SCALABLE-GRAPHICS` partial. The ordinary PS3 path
already had adaptive shadow-cascade, distant-terrain, and presentation-filter
protection, but no user-facing quality selection and no live water-quality
consumer. A quality control that merely changes a menu label would not close
that gap, and a new physical package is not justified while WP-955's
single-player result remains pending.

## Decision

Add first-class Performance, Balanced, and Quality selections to the native
pre-game page. Persist them in saved record v5 by consuming the two remaining
bits in byte 11; migrate v1 through v4 records to Balanced. Preserve older C++
aggregate callers by defaulting their internal combined-load configuration to
Quality, while the user-facing pre-game default is Balanced.

Treat the chosen preset as an upper bound on the existing adaptive policy:

| Preset | Shadows | Distant terrain | Ripple update | Filter allowed |
| --- | ---: | ---: | ---: | --- |
| Performance | 1 cascade | 50% | every 4 frames | no |
| Balanced | 2 cascades | 75% | every 2 frames | yes |
| Quality | 3 cascades | 100% | every frame | yes |

Adaptive degradation may reduce quality further, but recovery may not exceed
the user's bound. On PSL1GHT, pass the water divisor through
`RenderingManager` into `Water`. Accumulate elapsed time between ripple
updates so simulation time remains correct while render-to-texture work is
throttled. Leave non-PS3 water behavior unchanged.

Require a full Cell link and an owned-GOTY RPCS3 cabin run. The runtime gate
must observe saved-record v5 selecting Balanced and a marker emitted only
after the live terrain and water setters receive the resulting `2/75/2`
directives. Retain the existing owner-content, settings, parse, world-draw,
and independent framebuffer gates.

## Consequences

`REQ-SCALABLE-GRAPHICS` remains partial, but it now has persisted presets and
four bounded live consumers instead of only an automatic policy. Individual
advanced controls, outdoor water image/performance comparisons, representative
per-profile performance runs, and physical certification remain open.

RPCS3 evidence is implementation evidence only. WP-955 remains the only
requested physical package; WP-957 creates no package and changes neither the
single-player nor TES3MP physical gate. The ordinary PS3 path remains the
priority and this decision adds no CECHA/B work.

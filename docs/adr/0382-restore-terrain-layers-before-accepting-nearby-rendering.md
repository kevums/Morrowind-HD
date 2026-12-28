# ADR 0382: Restore terrain layers before accepting nearby rendering

Status: scoped submission fix verified in RPCS3; overall rendering pending.

WP1300 explicitly publishes the inherited view-depth unit and excludes only that
declared binding from the finite two-sampler terrain material. The source OSG
state is retained; unknown or malformed extra material bindings still reject.
All 21 previously missing terrain blend draws now submit in every sampled main
frame. Required layers must not be counted as unnecessary over-rendering simply
because restoring them increases draw count.

Keep the 4096 far plane, standard fog and disabled distant terrain/object paging
as the current nearby fixture. Correct remaining nearby rendering before
optimizing and reopening distant land. Terrain imagery is still unaccepted:
the old opaque-base workaround suppresses the first blend weight, so its color
is added at full strength beneath the restored weighted layers. Restore the
original weighted base replacement and subsequent additive composition.

Exterior tracing also confirms separate transparent and first-person callback
rejections. Their behavior must be represented explicitly; they are not blanket
passthrough candidates. This coast scene does not validate buildings, actors,
hands, effects, minimap contents or animation.

All 34 nearby checks, ten routing checks, 409 staged payload hashes and 14 build
restorations pass. Generic final session-summary failure is preserved. Changing
weather and static interpreter callback timings do not establish PS3 FPS.
See `reports/renderer/wp1300-terrain-global-depth-routing.json` for evidence.

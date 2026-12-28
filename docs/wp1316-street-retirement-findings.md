# WP1316: unmatched street retirement affects the residency comparison

`tools/analyze_street_residency_wp1316.py` checked stopped-run flags before
reading either TTY. It records trace/runner hashes and events in
`reports/renderer/wp1316-street-retirement-analysis.json`, using the closed
WP1315 street control 0002 and candidate 0001. No live guest files were read.

The control first reached its memory floor at 80 residents; the candidate first
reached it at 91. Later, control TTY line 1117 retires one `Imperial Guard` at
distance 2581.686. The player remains at the fixed fixture position. The prior
update has 80 residents, blocked activation and 8,036,352 bytes available. The
following update activates eight references and reports one retirement, 87
residents, 240 geometry entries cleared, 127 textures cleared and 9,084,928
available bytes. Kernel availability increased 1,048,576 bytes across that
interval; this is not an isolated allocation measurement for the guard.

The control eventually reaches 108 residents: eight initially retained plus 101
activations minus one retirement. The candidate has 83 activations, no retirement
or reported native-cache clearing, and 91 final residents. The final delta of
-17 therefore includes an unmatched retirement/cache-clear event. It does not
establish that the renderer reduced residency. The first-blocked delta of +11
also is not an isolated renderer memory improvement; simulation and allocation
histories differ. Previous rendering failures remain unaccepted.

Source inspection explains the event. `Scene::updatePs3ExteriorReferenceResidency`
removes references beyond their applicable radius, then calls
`clearNativeWorldResourceCache()` whenever any reference retired. It also flushes
unreferences, clears resource-manager caches and attempts allocator trim. The
bridge clears its entire native resource sink and finite-program cache. Native
cache entries strongly own geometry/images, so replacing this path needs explicit
lifetime and GPU-retirement handling. Simply deleting the clear call could retain
resources and prevent further nearby activation.

All 32 phase-timing samples end before the guard retirement. Post-retirement
upload count, stall duration and PS3 frame-rate cost are unproven. An earlier
control invocation has 75 texture uploads. Separately, the backend reserves 130
of 257 texture slots for UI, leaving 127 for the world, and uses capacity eviction.
These facts justify measuring texture churn. They do not attribute the earlier
upload burst to the later retirement or justify weakening UI availability.

The prepared `tests/fixtures/wp1316-seyda-neen-street-static-ai.txt` is the exact
existing six-line street fixture with a leading `ToggleAI`. SHA-256:
`0d0ba523110c18004de969e228af36bf9dc98eb99cbd80f857a0a4dea5eb160a`.
The setter accepts `-FreezeAI` as a separate optional variant and records the
request with runtime verification still false. Fixture bytes and PowerShell
syntax pass; the fixture has NOT been run. A control using the unchanged WP1314
EBOOT is now staged in
`artifacts/diagnostics/wp1316-street-static-control-rpcs3-v1`, with all 409 payload
and six owner checks passing. The stage reuses owner content through its junction.
See `reports/renderer/wp1316-static-control-stage.json` for exact identities.

The command is registered, the mechanics manager starts with AI enabled, and
the startup file executes before the render loop. This supports the intended
setup, not runtime verification. Console results are GUI text, so an absent
`AI -> Off` TTY line is not itself a failure. Check console/actor/retirement
behavior in the actual run. Particle simulation and gameplay defaults remain
unchanged. This diagnostic cannot establish full gameplay or AI performance.

Finish WP1316 V2 and test the original street fixture first. Then use the
static-AI fixture for BOTH executables if isolation is still needed. The
unchanged WP1315 comparer intentionally does not admit this new fixture hash.
A separate comparison must pin it and require matching retirement/cache
histories. Future retirement work should preserve nearby content while releasing
only unused resources, with GPU-safe lifetimes, shared assets, dynamic/particle
geometry, UI availability and post-retirement upload costs verified.

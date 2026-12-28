# WP1324 - separate later scene visibility from the early loading image

WP1323 (`85d77332`) submits the captured untextured shape, but the original
eighth-frame image precedes that submission. It also shows an isolated door
during loading. The closed run reaches 108 residents and repeatedly reports
the existing memory guard blocking further activation. Neither that early
image nor the final count establishes which nearby buildings remain visible.

This opt-in diagnostic retains the original 16-main-frame census, its pass and
rejection budgets, and its eighth-frame image. A separate coordinator counts
distinct primary SceneCam passes after that window. It samples passes 32, 96
and 192, reusing the real census sink only at those three points. Map, UI,
reflection and duplicate-eye callbacks cannot advance the count. Only a
finished primary pass with actual native terrain submissions can request an
image, and the request is consumed on that same presented frame. A stale
request is discarded. There is no assertion that a later frame is settled.

Later pass/rejection records use WP1324 markers and three separate image/marker
pairs. They do not consume or extend the original detail counters. Draws flow
through the same finite shader and native resource sinks. The change does not
alter geometry acceptance, material/fog behavior, memory floors, camera
distance, resource lifetimes or first-person routing.

The existing street setter's optional CaptureLaterScene switch adds exactly
one sentinel, containing `WP1324` and a newline, to the hashed payload. The
runner explicitly collects its six output files after stopping the selected
RPCS3 and restores any prior files. The owner-content junction remains shared.
The particle assessor's optional later-scene mode requires that exact sentinel
and a 410-file audit; its ordinary 409-file mode is unchanged. The default
control passes on closed WP1323 evidence, while requesting the absent extra
sentinel correctly fails only its audit gate.

Host/native exec 88603 is terminal zero. Both capture-policy tests pass with
Werror, including preservation of the original eighth-frame image, de-duplicated
eyes, failed terrain, stale requests and the three-observation bound. A separate
image/pass join test rejects 12 malformed records. The native overlay recompiles
only OsgNativeWorldBridge and RsxRenderDevice, with actual pinned dependency
preflights; it reuses 14 verified WP1323 objects. All input and link checks pass.
No original object/archive is replaced. Scratch link archives are removed.

Finalizer 77243 is terminal zero. All 39 original inputs, zero remaining savres
branches and five import checks with 585 imports pass. Native artifacts are in
`artifacts/diagnostics/wp1324-later-scene-nativepack-v1`:

- Raw: `e14e4c5945fb0528b9d43bde9dc09c6383b6b452e20bdddc70b2b5e22390c467`.
- Linked: `b9d284b3ffb636beffffa3ea0284335e88f13dafb88b7adbec8df96d9e013512`.
- EBOOT: `8819c463ad8c74bb2f0000c8d33c54745e85e76061048345c4469796cdc32d38`.

Runtime exec 10817 is terminal zero after 316.171 seconds with the unchanged street fixture, mono 720p,
balanced settings, far plane 4096, and distant terrain/object paging disabled.
Stage: `artifacts/diagnostics/wp1324-street-candidate-rpcs3-v1`.
Closed evidence: `reports/runtime/wp1324-street-candidate-rpcs3-0001`.
Selected RPCS3 is stopped, all four configuration/input identities are restored,
and its temporary profile is removed. All 410 payloads and six owner files pass
the post-run audit. No fatal/CELL_ENOMEM lines occur. The generic nested menu
gate is inapplicable to this street fixture; outer collection/restoration passes.

## Closed captures and limits

The original main window is frames 184-199, with its eighth-frame image at 191.
The original comparator passes eight fixture/restoration and seven render gates.
Its old exact rejection gate still expects the fixed untextured failures; the
WP1323 transition comparator requires exactly one successful native submission
for each removed reason-13 count at frames 197-199. All other counts remain exact.
The raw failed report is retained alongside the passing derived comparison.
Particle (8), additive fog (11) and untextured (6) checks pass against that chain.

All three later captures join to successful native SceneCam passes at frames
231, 295 and 391, respectively 32, 96 and 192 main passes after the old window.
They retain ten weighted terrain bases, 29 later layers, water and sky, with
zero lowering skips. The only extractor rejection reasons are 2 and 6, one each, matching the
original callback/drawable categories. Detailed identities were not recaptured
in the later window. There are 139, 139 and 166 native draws;
all three samples contain two particle submissions and one repeated fingerprint.

All four images were viewed. The early image again contains an isolated right
door. The right building's surrounding facade, roof and chimney are visible in
all three later images, as is chimney smoke. The left facade, terrain, actors,
sky and HUD remain visible. This resolves the sampled isolated-door concern as
an early loading-stage effect. It does not certify every building, independently
identify Tri_Box02 pixels, or establish the separate flame's appearance.

The nearest preceding and following residency records report 88 residents around
each later image. The 32 updates between the first two captures and 48 between
the next pair all report memory blocking, without activations or retirements.
These are TTY neighbors, not frame-identified loading records. The changed draw
count at the third image occurs without additional residency in that interval;
actor positions also change. Neither count alone establishes over-rendering or
a frame-rate improvement.

Later, Indrele Rathryon retires and the global cache clear frees 277 geometry
entries and 127 textures. The original control retires an Imperial Guard and
clears 240 geometry entries and 127 textures. Final residency is 109 versus 108;
the last activation heap sample still has only 7,120 free allocator bytes. The
different actor, timing and cache clear confound any attribution of that one
extra resident to this diagnostic. All three later images precede this event.
Complete loading and physical PS3 performance remain unproven.

Next: implement and validate the separate first-person depth/color contract,
retain the loading memory guard, and investigate the remaining nearby content
budget before extending distant terrain. WP1312 v2.37 remains the hardware
reconnect package. No newer hardware package is promoted by this checkpoint.

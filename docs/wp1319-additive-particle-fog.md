# WP1319: additive particle shader and fog

WP1318 proved that the four attached fire shader stages differ from the mapped
smoke stages only by enabling `ADDITIVE_BLENDING`. The captured active branch
uses linear absolute view-space depth and fades RGB toward black. It does not
change alpha. Radial fog, exponential fog and sky blending are disabled.

The catalog now admits only that exact fire hash as WorldLit:
`f12d9124144400869208e8e94f51552e2220f873221b8a94da9eab1575e571dd`.
`WorldFragmentState.hpp` provides the production cache key and fog endpoint.
The key preserves alpha-test/reference identity and adds additive fog. The
RSX cache prepares separate immutable microcode entries for normal weather fog
and additive black fog. Existing eight-slot limits, retirement epochs, fences,
frame-state locking and hardware blend factors are unchanged. Every consumer
of the changed catalog/backend header was recompiled, including the owner of
the backend instance.

The completed WP1318 source-capture code is removed; bounded WP1317 particle
submission records remain. The opt-in nearby diagnostic observes ordinary fog,
the first additive draw, and ordinary fog after it (phases 1, 2 and 4). Each
record checks all occurrences of the selected RGB constant directly in local
microcode. These are three observations per process; they do not alter draw
acceptance or the constant values.

## Build and host verification

`control_additive_fog_units_wp1319.py` found 11 affected engine consumers and
five linked RSX consumers across 762 unique original dependencies. Three
standalone RSX probe objects are outside the engine's linked runtime. Fifteen
unchanged objects were recompiled and matched their original bytes; the bridge
reuses its already exact WP1317 control after checking every non-census input.
All 16 controls pass, with original objects, archives and Ninja state unchanged.
Exec 65538 ended zero. The control summary is
`reports/renderer/wp1319-native-control-summary.json`.

The host test generates actual four-stage OSG programs from the full captured
source. Original-control exec 6583 reproduces the fire rejection. Candidate
exec 69100 maps fire and smoke, retains cache behavior and rejects unreviewed
source mutations. Production fog-key/endpoint tests cover normal/additive/normal
selection, distinct alpha thresholds, both depth signs, before/inside/beyond
the fog interval, unchanged source alpha and unchanged weather state. Both
host sessions ended zero. See `reports/renderer/wp1319-additive-fog-host.json`.

`build_additive_fog_candidate_wp1319.py` checks the explicit five-file source
manifest, compiles all 16 linked consumers in isolation, and verifies actual
dependency files. Only the four backend-header consumers acquire the one new
header. It verifies every replaced and unchanged archive member, substitutes
the affected direct object, and uses the exact WP1316 link control. Original
build outputs stay unchanged; scratch archives are removed after success.

Producer exec 62737 ended zero. Only three object payloads changed: the program
mapper, census wrapper, and RSX backend. Raw ELF:
`171b80aabb233ffdf7bf5c4ac0278a29523c75d07c6b0508a10b3093d55a98e1`.
Finalizer exec 25384 ended zero. Linked ELF:
`f1fbf52132be10a665e9473c712088ddf773d0c574f650d98833fd3ee3eea7da`.
EBOOT:
`a67ef3126c2c4ee5acf505280d53dcb703db719dad4f6a364e0d08487e94f1ad`.
Native output is `artifacts/diagnostics/wp1319-additive-fire-nativepack-v1`.

## Runtime gate

The original street fixture, mono 720p, balanced quality, far plane 4096 and
disabled distant terrain/object paging remain unchanged. The original street
and particle assessment gates are inherited in full. The additive assessment
also requires every observed fire/smoke draw to reach the backend with its
correct blend/depth state, and verifies all three fog-constant observations.
It rejects WP1318's real closed failed-fire evidence; see
`reports/renderer/wp1319-old-fire-negative-control.json`.

Runtime exec 11506 collected successfully in 316.700 seconds and is terminal.
The selected RPCS3 is stopped. Stage:
`artifacts/diagnostics/wp1319-street-candidate-rpcs3-v1`. Closed evidence:
`reports/runtime/wp1319-street-candidate-rpcs3-0001`. There are no fatal or
CELL_ENOMEM lines. The generic runner's menu-action gate still returns one
because this diagnostic uses the street fixture; collection/restoration succeeds.

All eight original street controls, eight rendering checks, eight inherited
particle checks and eleven additive-fog checks pass. In main frames 179-194,
all 11 reached fire draws submit additively and all three reached smoke draws
submit with alpha blending. The eighth main frame contains a successful
particle submission. There are no lowering skips. Terrain, water, sky and the
original ordinary-draw floor are retained; the original rejected callback and
missing-UV cases are not silently admitted.

In frame 184, epoch 0, the fire draw selects slot 1 / offset 238701312 with
RGB fog `(0, 0, 0)`. The following normal draw in that same frame selects
slot 0 / offset 238703040 with weather fog `(0.807843, 0.890196, 1.0)`. Both
readbacks match every patched RGB occurrence. This verifies the same-frame
switch uses distinct immutable cache entries. The unchanged first ordinary
observation also matches. See
`reports/renderer/wp1319-additive-particle-fog-assessment.json`.

All 409 payload and six owner-file identities and all four configuration/input
hashes are restored. Final residency equals the control at 108; both runs have
one actor retirement/cache-clear event, but their timing differs and AI remains
unpaused. This does not establish an isolated performance or memory improvement.

The reviewed capture retains the left building, terrain, three actors and HUD.
The right-hand door still lacks its surrounding building while streaming;
persistent absence after streaming is not proven. Although the captured frame
submits fire, this view does not independently establish flame/smoke appearance.
See `reports/renderer/wp1319-street-visual-review.json` and
`reports/renderer/wp1319-street-runtime-summary.json`.

No full nearby-rendering or hardware-performance acceptance is claimed.
First-person depth routing and other object/rejection cases remain unresolved.
WP1312 v2.37 remains the hardware test package.

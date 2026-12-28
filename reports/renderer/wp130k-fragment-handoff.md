# WP-130K epoch-owned fragment handoff

Status: `rpcs3_same_process_visibility_complete_outdoor_handoff_open`; evidence
level: `synthetic_shadow_producer_followed_by_live_census_world_replay`.

## Outcome

The native PS3 backend no longer rewrites one bound `world_lit` fragment
program. It owns eight immutable fragment copies in each of three retirement
epochs, patches a copy while inactive, and binds it only after a PowerPC memory
barrier. Epoch fences now protect microcode even when no geometry or texture
allocation happens to be queued in that epoch.

The shader also has a bounded PS3 ambient fallback. It preserves lighting that
is brighter than the captured frame ambient and floors darker/zero vertex
lighting at that ambient. This was the smallest verified correction after the
same geometry and draws could be forced fully white through a directly patched
fragment constant while correctly decoded vertex ambient still yielded a black
scene.

The current 2,608-byte fragment program uses 62,592 bytes for the complete
three-epoch, eight-variant pool. A ninth distinct `(alphaTest, alphaRef)` state
in one frame fails closed. The Census capture uses one state: all 280 packets
have alpha testing disabled.

## RPCS3 result

The finalized v0.36 binary ran three consecutive times on pinned RPCS3
`0.0.42-19745-2dc6cf01`, firmware 4.93. In all three executions, the synthetic
producer first rendered three distinct color-encoded shadow maps, then the
live Census Office replay accepted all 280 packets and 21,795 triangles with
zero rejects. Each live replay produced 2,304/2,304 non-clear sampled pixels.

The first run after relinking produced sample/image hashes
`0xac93620a172f32b5` / `0x1fb63196321aec58` and completed the full probe with
zero failures. The next two warm runs both produced
`0xce1eed6cc97c81f4` / `0x4f9ca2747d84845a`. They passed the active shadow and
live gates, then hit the already documented RPCS3 native-depth sampling stress
flake. Exact cold/warm image identity and a three-run full legacy-suite pass
are not claimed.

The retained warm image is
`reports/runtime/wp130k-rpcs3-v036-ambient-floor-run8-final/openmw_ps3_wp130k.png`.
Its SHA-256 is
`46b74c7ad4db7304dc1960b660a38a08c40ca6f9284f05deadf7e8f3c55c3e52`.
The full passing run's TTY SHA-256 is
`4e86603641fb4134466d2f7ee50e80ade2bd51532ad3e04339490961c5cc325d`;
its RPCS3 log SHA-256 is
`7cb882ac0d661d500d448b69712532262d77a80e51e723ea67d8e9c62be39f1a`.

## Evidence boundary

This closes the prior same-process black-world defect: native shadow producer
work can precede a fully visible live world replay. It does not yet prove a
live producer-to-consumer shadow result. The Census capture contains no caster
packets, so its three borrowed maps are cleared to neutral white and shadow
contribution is disabled for this probe.

The ambient floor approximates OpenMW lighting when material ambient is below
the global frame ambient. Current Census material evidence is predominantly
unit ambient, but exact material-aware fallback remains open. The active image
gate is stable across three executions; exact pixels are stable across the two
warm executions only.

Outdoor traversal, real caster packets and cascade matrices, distinct sampled
outdoor shadows, frame-packed stereo, frame rate, and physical-console behavior
remain unclaimed. The older native-depth-as-texture stress failure is isolated
after the active gate and is not the ADR 0019 production shadow route.

## Verification and rolling update

Release and ASan/UBSan OSG CTest suites each pass 9/9. The renderer evidence
suite passes 37/37 and the exact offline shader lock verifies. The strict PS3
GCC 13 build succeeds with warnings as errors. One finalized RPCS3 execution
ends with `OPENMW_PS3_RSX_PROBE_END failures=0`; two additional executions
certify the shadow and live stages before the legacy depth stress flake.

`wp130-v0.36-ambient-floor` remains a two-file rolling update containing only
`PARAM.SFO` and `USRDIR/EBOOT.BIN`. The final package SHA-256 is
`8561d2bc46502baf48ebfadbbb2731dac81e5fe6606490f7c25c27a9d4306efe`;
the EBOOT SHA-256 is
`1ce1c90b429ab8e31071e7cc346bcb6d78f0f76e263fb6866b7362aec45bce7b`.

## Next gate

Capture a real outdoor main-camera frame with shadow-caster packets and cascade
matrices, then replay its producer and consumer without neutralizing the maps.
No physical-console action is requested at this checkpoint.

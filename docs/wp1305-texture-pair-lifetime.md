# WP1305: Keep both textures alive while lowering a terrain draw

The real resource sink does not protect the diffuse handle already selected
for a draw when ensureTexture loads its blend map. evictTextureForBackendCapacity
can release that exact handle. The native terrain backend validates handles at
submission, so this can reject a draw before any GPU command is issued for it.

A host probe links the checked, unchanged OsgNativeResourceSink object and uses
a backend that enforces a two-texture capacity and validates handle lifetime.
The first diffuse-A/blend-B draw submits. The next diffuse-A/blend-C draw hits A
in the cache, evicts A while loading C, and fails with a stale handle. B was an
eligible victim, so two slots suffice if the pending pair is protected.
Control result: first accepted=1, second accepted=0, stale submissions=1,
capacity evictions=1, resource status=22 (BackendRejected). This is an explicit
expected-bug probe, not a passing renderer acceptance result.

Control artifacts: artifacts/diagnostics/wp1305-texture-pair-lifetime-control-v1.
Report: reports/renderer/wp1305-texture-lifetime-control.json.
Source sink SHA a5681db43a154127d3e38fe5389f34f653ee5bc3eb156189d2165930de3c113c.
Entry tools/run_texture_pair_lifetime_probe_wp1305.py refuses stale host objects
and uses the configured compile/link arguments. The source fixture reuses the
existing geometry/texture helpers and checks the actual lowering path.

The production backend currently reserves 130 of 257 texture slots for UI,
leaving 127 world slots. This makes pressure relevant to the larger observed
working sets, but does not prove this defect caused WP1304's live initial-frame
failure. WP1304 reproduced a weighted terrain BackendRejected on main frame 268,
without a frame-state rejection on that frame. The raw backend reason is zero,
so it does not independently establish texture eviction as the runtime cause.

The source fix passes the selected diffuse handle to ensureTexture when loading
the blend map, and excludes that handle from backend-capacity eviction. The
protection lasts only for that lowering call. Budgets, slot counts, cache policy
for other draws, and backend rejection behavior are unchanged. With insufficient
capacity and no eligible victim, the draw fails before submission.

The same two-slot probe now submits both draws with zero stale submissions and
one capacity eviction. Ten additional cases pass: complete-pair reuse without
uploads; six rotating pairs under pressure; one shared image in both roles using
one slot; rejection of a distinct pair with only one slot, preserving the diffuse;
and reuse after that rejected draw. Clearing residency also releases all handles.
The existing host osg_resource_lowering CTest and configured PPU syntax checks
for OsgNativeResourceSink and OsgNativeWorldBridge pass.

Fixed artifacts: artifacts/diagnostics/wp1305-texture-pair-lifetime-fixed-v2.
Report: reports/renderer/wp1305-texture-lifetime-fixed.json. No full WP1305 PS3
build or candidate runtime has run yet. The next comparison must keep the frozen
WP1304 nearby fixture and its strict first-frame gates. Do not claim runtime
causality, reduced upload churn, physical performance or renderer acceptance
until those measurements exist.

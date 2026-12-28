# WP1331 empty hand passes

WP1330 established a real equipped Iron Dagger path through the native color
and depth passes. Its ordinary street run also exposed avoidable work: an empty
hand bin still bound the private hand target, cleared its depth, entered the
depth-only pass and restored the scene target. Those empty frames consumed the
32-observation hand trace budget before a later weapon draw.

## Empty-content guard

`OsgRenderLeafBridge.cpp` now skips that attachment sequence when the known
hand callback has no leaves, including leaves in ordinary child bins. It keeps
the previous leaf and scene target intact. Unknown or nested callbacks and
malformed leaves retain the existing validation and rejection behavior; they
cannot be silently classified as empty. Whole-root dynamic completion still
runs through the existing owner.

The opaque-depth producer snapshot remains. This change does not claim a GPU
memory saving or remove the snapshot allocation/copy. The native diagnostic
prints at most eight empty-bin records. Empty frames use the separate snapshot
trace budget, preserving all 32 hand observations for real geometry.

## Host and native build evidence

The final host fixture covers mono, both frame-packed eyes and both SBS eyes.
It checks empty direct/state-graph/child bins, operation without a hand target
when the producer is absent, preserved ordinary traversal and dynamic
completion, real geometry in child bins, nested callback rejection and malformed
hand state cleanup. Existing ordered-pass and error cases also pass.

The intermediate failures remain recorded. V1 used a dynamic ordinary opaque
leaf even though that route intentionally rejects dynamic geometry. V3 then
used child bin -1 as an ordinary hand child, but that number has an existing sky
route. Correcting those fixture assumptions produced the passing V5 fixture;
the production change did not change between those test iterations. V5 links
the unchanged V3 core objects, whose separate renderer regressions passed.

Retained host evidence:

- Core: `artifacts/diagnostics/wp1331-host-v3` and its closed log under
  `reports/renderer/wp1331-host-v3.log`.
- Final fixture: `artifacts/diagnostics/wp1331-host-fixture-v5` and
  `reports/renderer/wp1331-host-fixture-v5-result.json`.
- The earlier V1/V2/V4 failure artifacts remain available for diagnosis.

The incremental builder pins the WP1330 identity, recompiles only the extractor
and reuses 30 verified objects. It checks every ordered member of the three
scratch archives; the unchanged engine-app and RSX archives must reproduce
exactly. This unit has no engine-source dependency, so no source overlay
transaction is needed. All 39 protected originals remain unchanged.

Native root: `artifacts/diagnostics/wp1331-empty-hand-nativepack-v1`.
Finalization passes with zero inline-savres branches and 585 valid imports.
`reports/renderer/wp1331-native-candidate-verification.json` rehashes 2,381
files and accepts the native build, retained originals and corrected host test.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Raw ELF | 94,729,712 | `f6c67fe56cbccfd03a391973ba700e64312adff29b4c0c80aa8e098da7e43ffb` |
| Linked ELF | 56,108,408 | `bb4261c640af87d889af1ca834cf13e6de23b1471792825b1f5d5addbb193d93` |
| EBOOT.BIN | 18,572,464 | `fcdb48e98d858cb5a6f7a9fc77087efe65643b9a95e1d53d76ebc8762727a071` |

## Runtime acceptance design

Run the same ordinary street and an equipped fixture whose controller draw
waits until the first later capture. That capture follows 16 initial and 32
later main passes, beyond the old hand trace budget. The helper checks only
the fresh marker's existence. Assess closed, stopped runs with restored input
settings, unchanged staged payloads and joined capture/pass identities.

The new assessor requires empty-bin bypass records with no active empty hand
scope. For the delayed draw it additionally requires 32 nonempty observations,
each with seven color and seven depth leaves, after the first later capture.
The negative control correctly rejects the old WP1330 ordinary run, which
contains 32 active empty hand scopes.

The ordinary run `reports/runtime/wp1331-street-candidate-rpcs3-0001` closes
after 330.115 seconds with no fatal or cell-memory errors. Its post-run audit
verifies 410 payloads and six owner files; all four emulator/input identities
restore. All 11 shared scene checks and six empty-hand checks pass. There are
eight empty-bin records, eight snapshot-only observations and no active hand
attachment scope. The three later captures show buildings, actors, smoke,
terrain and HUD; the last shows two actors. No hand or weapon was requested.

The ordinary early sample has 130-190 submissions and 34,423-39,106 triangles.
Later submissions are 139/139/166. Callback time spans 81,503-142,338 us; this
does not establish a frame-rate improvement over WP1330. The remaining sampled
rejection is the custom `DebugCustomDraw` drawable. This identifies the rejected
class; it does not establish complete nearby-object or debug-rendering support.
The final ordinary residency is 109 with 8,036,352 bytes available, below the
unchanged 8 MiB activation floor. WP1330 ended at 94 ordinary residents. These
different populations and the interpreter-based emulator run preclude a direct
hardware FPS conclusion.

The delayed equipped run
`reports/runtime/wp1331-late-hands-candidate-rpcs3-0001` closes after 325.746
seconds. Its payload/restoration checks and all shared and delayed-hand checks
pass. The first later capture precedes every nonempty hand trace: line 805 versus
the first at line 809 in the closed TTY log. All 32 observations have seven color
and seven depth leaves, one hand bin and snapshot, and zero aborts/unsupported
bins. Eight earlier snapshot-only observations have no active hand scope.

Visual inspection confirms no drawn hand/weapon in the first delayed capture;
the next two show the dagger and blue-gray hand in different poses, with the
scene and HUD retained. This verifies visibility after delayed input. It does
not validate grip/pose fidelity or complete animation: those require a reference
comparison and targeted nearby-wall depth checks.

The delayed run ends at 108 residents with 7,774,208 bytes available. Its early
callback range is 75,073-132,675 us, and later submissions are 139/153/153. The
weapon contributes its expected two passes. The existing memory-floor and
population differences remain; do not infer an FPS improvement from these runs.

Reports under `reports/renderer/` are `wp1331-street-routing.json`,
`wp1331-street-assessment.json`, `wp1331-late-hands-routing.json`,
`wp1331-late-hands-assessment.json` and `wp1331-runtime-review.json`. The last
binds both closed runs, six inspected captures and the relevant source hashes.
The shared routing reports retain their WP1330 assessor-family identifier;
the WP1331 wrapper reports identify this checkpoint and its additional gates.
The generic menu-action gate is false for both direct-save fixtures and remains
separate from their passing renderer checks. Selected RPCS3 is stopped.

Physical hardware, frame-rate targets, close-wall/animation fidelity, stereo
gameplay and Move remain separate open gates. Hardware testing remains WP1312
v2.37 for the pending controller timeout/reconnect result.

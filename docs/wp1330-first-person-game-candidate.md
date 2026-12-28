# WP1330 first-person game candidate

The hardware test package remains **WP1312 v2.37**. WP1292 boots and accepts
controls; the owner's remaining report concerns recovery after a controller
times out. WP1312's physical reconnect result remains pending. This renderer
work does not establish the full port's hardware or frame-rate acceptance.

## Reconstructed production source

WP1329 implemented the real first-person callback contract but only compiled
five isolated native units. A complete game needs the production engine source
that produced the retained WP1316 libraries, including the later input, save,
stream, cache, scene and particle changes.

`prepare_engine_baseline_wp1330.py` reconstructs 27 files in a scratch tree,
using the retained parked input/save files and cumulative overlays. All six
retained applied-source hashes match. `reproduce_engine_consumers_wp1330.py`
then compiles all 15 newly affected engine objects using their original rules.
Every result is byte-identical to the corresponding unique original archive
member. All 39 protected originals restore, and the recorded dependency union
contains 1,464 files. These controls are retained in
`artifacts/diagnostics/wp1330-engine-controls-v1/engine-control.json`.

The candidate builder uses that source transaction plus the WP1329 callback
overlay. It rebuilds 28 consumers and reuses three verified WP1325 objects,
replacing 31 objects across three archives and the direct game-shell object.
The additional consumer beyond WP1329's initial plan is MyGUI's render manager:
it includes the restored production resource-cache header. Archive replacement
preserves all other members and uses the exact previously reproduced native
link recipe. Original source is restored even after a compile/link failure.

## Additional guards and host evidence

Invalid numeric hand eye tags can no longer fall back to mono. The new negative
case verifies extraction abort and state restoration. Missing-bridge cleanup
does not decrement an inactive dynamic-object counter. Separate bounded trace
budgets retain evidence for hands drawn after the initial world snapshots.

`artifacts/diagnostics/wp1330-host-v1` passes the existing color-mask,
untextured-state, particle, transparent traversal and OSG extraction checks.
The first-person fixture passes all five profiles, ordered passes, dynamic
completion and failure cleanup. The closed log is
`reports/renderer/wp1330-host-v1.log`.

## Game fixture and acceptance

The ordinary street fixture keeps the same player, weather, nearby actors,
4,096-unit far plane and fog, with distant terrain and object paging disabled.
The equipped variant adds/equips `iron dagger`, verified in the owner's
Morrowind master (`w\\W_iron_dagger.nif`). Its virtual controller sends one draw
button press after the fresh eighth-frame street capture exists. The helper
checks file existence only; it does not inspect a live guest log.

`assess_first_person_game_wp1330.py` accepts only closed/restored runs and keeps
callback-routing checks separate from image, animation, stereo and hardware
acceptance. Its negative control rejects WP1325 as first-person evidence because
that build has no hand/snapshot callback records.

The full native candidate linked and finalized successfully. Its closed audit
rehashes 2,455 retained files, confirms all 28 rebuilds and three reused objects,
and verifies the restored originals. The binary has zero inline-savres branches
and 585 valid PS3 imports.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Raw ELF | 94,729,432 | `ad9d19c3714bb614c3639f5277ea9ea164c3e716b9dda60a86057c9ae85fc16c` |
| Linked ELF | 56,108,408 | `340e6ade751222e55b38e91e1070d8d0806c5b5a0dbcf7eba25b79b4ad0f25d2` |
| EBOOT.BIN | 18,572,016 | `19959bcc7e52ed3a0a0306bc9ec0f33c22bf31bc0e5374d36f696859d4cc665c` |

Native root: `artifacts/diagnostics/wp1330-first-person-nativepack-v1`.
Audit: `reports/renderer/wp1330-native-candidate-verification.json`.

Both real-game runs completed and closed: `wp1330-street-candidate-rpcs3-0001`
and `wp1330-hands-candidate-rpcs3-0001` under `reports/runtime/`. Each verifies
410 staged payloads, six owner files and restoration of all four selected
emulator/input identities. Both run about 325 seconds with no fatal errors or
cell ENOMEM. The generic menu-action gate remains false because these are
direct-save street fixtures; renderer collection and acceptance are evaluated
separately. The live `handoff=0` progress field did not reflect the successful
handoff found in the closed evidence. It is not a startup-failure signal here.

The ordinary street passes all 11 routing/scene checks, with 16 initial primary
samples and all three later captures joined to their completed native passes.
The repeated extractor rejection count drops from two to one; the remaining
reason is 6. Buildings, two actors, chimney smoke, terrain and HUD are visible.
Water is submitted, but this view is not a full water-effects visual test.

The equipped fixture records the actual draw-button press/release. Its first
11 hand-bin observations are empty; the following 21 contain **seven color
leaves and seven depth leaves**, one snapshot and one hand bin, with no abort
or unsupported bin. All four additional hand checks pass. All three later
images show the drawn dagger/hand with the scene and HUD retained. This is a
bounded mono equipped-weapon visibility result, not full animation, pose,
alpha/translucency, close-wall occlusion, stereo or Move acceptance.

Reports: `reports/renderer/wp1330-street-candidate-assessment.json`,
`reports/renderer/wp1330-hands-candidate-assessment.json`, and
`reports/renderer/wp1330-runtime-review.json`. Negative controls reject both
the old callback-free baseline and this candidate's empty-hand scene when
nonempty hands are required.

## Remaining work

There is no frame-rate improvement claim. The ordinary candidate's final
residency is 94 versus WP1325's 88; the equipped fixture ends at 80. All reach
the existing 8 MiB activation floor, and surrounding actor/residency work
continues to confound direct timing comparisons. Do not lower that floor to
hide the issue or resume distant-land optimization as the primary task.

The real-game run also reveals avoidable work worth addressing next: a
holstered/empty hand bin still enters the private-depth/depth-only target
sequence. It also consumes the hand trace budget before a late weapon draw.
Skip empty hand attachment work without skipping real geometry or dynamic
completion, then extend actual animation/occlusion and stereo checks. Keep
the successful seven-leaf two-pass case and nearby visibility intact.

No hardware package is promoted. WP1312 v2.37 remains the controller reconnect
test; physical hardware, final frame-rate targets and the full port remain open.

# WP1439: distance controls and repeatable exterior insertion

The owner asked this task to review **Port OpenMW VR to PS3** and continue its
draw-distance work. That task's latest report was that new areas and revisited
areas still lose scenery after WP1436, despite faster activation. It also asked
for usable distance controls and fog. No new RPCS3 run was requested.

This is a source candidate layered over WP1438, preserving the earlier cursor,
text-entry keyboard, loading wallpapers, and Mod Config work. It does not alter
the installed WP1436 package or the parked build objects.

## Changes

- Initial cell insertion catches failures per object, but previously registered
  every enabled initial reference as resident anyway. Track failed insertions,
  remove partial render/physics state, and leave those references eligible for
  another attempt. A failure during streaming also removes its partial state
  before retrying, avoiding the duplicate-node early return on a later attempt.
- Each failed reference waits two seconds before another insertion attempt.
  Other candidates can proceed, with the existing eight-entry queue, admission
  guards, and three-millisecond between-insertion budget. Failures that consume
  the time slice yield until the next update; they do not remain first in every
  queue. Successful insertion clears retry state. Cell unload still removes the
  reference and its retry state together.
- Both stock view-distance sliders now show a PS3 range of 2048–4096 world units
  and continue to use the persisted `Camera/viewing distance` setting. Exterior
  activation uses the smaller of this setting and the automatic quality limit.
  Retirement retains a 512-unit hysteresis band. A slider change invalidates the
  stationary completion gate immediately, so shrinking distance retires excess
  scenery even without walking, and growing distance resumes settling.
- Ordinary gameplay without the old wide-scenery diagnostic sentinel now uses
  the bounded scenery tier. The existing explicit distant-structure tier is
  preserved. Existing scenery type filters, active 3x3 cell grid, near-object
  priority, collision/actor replacement protections, and memory floors remain.
- Exterior land fog ends no farther than the bounded requested/automatic
  distance and starts no later than 75% of that endpoint. Denser weather fog is
  retained. Interior fog, underwater fog, and fog colour remain unchanged.

## Preparation and validation

Run in the existing WSL build environment, from the repository root:

```sh
python3 tools/prepare_draw_distance_wp1439.py SOURCE PRIOR BASELINE OUTPUT
python3 tools/test_draw_distance_wp1439.py OUTPUT HOST_OUTPUT
python3 tools/check_draw_distance_wp1439.py SOURCE OUTPUT BASELINE OBJECT_OUTPUT
```

`SOURCE` is the applied WP410 engine source, `PRIOR` is the WP1438 combined
candidate, and `BASELINE` is the retained WP1436 native candidate identity.
Preparation verifies hashes of retained overrides and records the actual input
hashes. The compiler checker uses the retained unit flags and rebuilds every
recorded consumer of `scene.hpp`, including transitive quote includes. The nested
reference layout changed; a later link must use those rebuilt consumers together.

The final source is `artifacts/diagnostics/wp1439-draw-distance-source-v3`.
The checked-in engine overlay is
`overlays/openmw-0.51.0/wp1439-draw-distance.patch`.

Host ASan/UBSan checks cover repeated area changes with a bounded queue, repeated
repopulation with eight persistently failing nearest references, transient retry
recovery, distance bounds, quality caps, fog limits, the actual extracted
stationary distance-change gate, and existing transition recovery, heap admission,
replacement, and candidate-order regressions. These are policy/source checks,
not an engine gameplay test.

Native checks comprise the full 14-unit consumer build in
`wp1439-draw-distance-objects-v1`, the final fog unit in
`wp1439-draw-distance-fog-objects-v2`, and the final scene unit in
`wp1439-draw-distance-scene-objects-v3`. The final selection report verifies
selected source hashes against the final candidate.

## Remaining validation

No EBOOT link, PKG generation, RPCS3 run, or hardware run is included. These
source defects can cause missing objects, but are not established as the only
cause of the owner's observed gaps. Actual repeated door returns, long walks,
save reloads, swamp coverage, and performance still require gameplay validation.
Far scenery remains restricted by the existing reference filters and memory
admission rules; this change does not promise every object out to 4096 units.

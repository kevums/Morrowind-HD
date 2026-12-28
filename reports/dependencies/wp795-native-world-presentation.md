# WP-795 native-world presentation gate

WP-795 passes the internal native-world presentation gate twice in RPCS3. The
exact 18,564,224-byte EBOOT has SHA-256
`005ceea02797c726ff46c4a859759d73106d69eea4cc076686dc7fcbb50a305b`.
Both static-interpreter runs used the legal generated triangle fixture and the
official TES3MP server at `192.168.7.5:25565`, then recorded this ordered trace:

```text
OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=1 status=requested frames=2 presents=3 buffer=0 world_draws=1 draws=116 geometry_uploads=116
OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=2 status=world_frame_ended frames=2 presents=3 buffer=0 world_draws=1 draws=116 geometry_uploads=116
OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=3 status=filter_ready frames=2 presents=3 buffer=0 world_draws=1 draws=116 geometry_uploads=116
OPENMW_PS3_NATIVE_WORLD_PRESENT_TRACE schema=1 stage=4 status=presented frames=3 presents=3 buffer=0 world_draws=1 draws=116 geometry_uploads=116
```

This closes the internal gap after WP-790's durable submission marker. The
first world-bearing frame completed native-world end, restored the selected
presentation filter, and returned success from the RSX flip submission path.
Both certified runs also passed session readiness, renderer handoff, engine
entry, diagnostic-content load, new-game start, interior activation,
engine-loop survival, and native-world activity with zero fatal lines.

## Repeatable gate

`scripts/run-native-world-presentation-rpcs3-wp795.ps1` composes the pinned
WP-705 runner instead of changing it. It clears only the WP-795 guest trace,
requires every existing strict gate, copies the closed trace into the evidence
directory, and accepts only the exact `1,2,3,4` / `requested,
world_frame_ended,filter_ready,presented` sequence with at least one world draw
and one geometry upload. The second certified run used this wrapper and
promoted the presentation verdict into `result.json`.

The initial wrapper revision encountered a PowerShell strict-mode comparator
edge case after attempt 02 had already passed the base gate and captured the
same successful trace. That harness-only run is not counted. The corrected
wrapper then passed attempt 03 cleanly.

## Scope and hardware boundary

The WP-795 v1.30 package and its 359-file fixture-bearing stage are explicitly
RPCS3-only and are not a hardware handoff. No Bethesda or third-party content
is present. The active physical target remains the byte-exact WP-790 v1.29
legal-triangle package, SHA-256
`281b344054746aea186ca11b00113456583e9ce2c955ba59d0595d33a14ebcd8`.

WP-795 proves a successful internal presentation/flip submission in RPCS3. It
does not prove displayed pixels by screenshot or readback, visible output on a
physical PS3, playability, full user-owned content, or post-load TES3MP
replication. The next decision should be based on the pending WP-790 hardware
markers, traces, `openmw.log`, and visible result; no new hardware package is
warranted before that evidence arrives.

# ADR 0290: Classify the final marsh residency limit

## Decision

Treat WP1125's remaining pale marsh view as a bounded streaming-selection gap,
not a failed RSX frame. Preserve the 8 MiB activation memory floor. The next
production experiment will keep ordinary near references first and favor
camera-visible references within the existing 2048-to-4096-unit extended-
scenery tier as the camera turns.

## Evidence

`reports/renderer/wp1126-final-residency-audit.json` reconstructs the accepted
WP1125 warm run from initial-reference, activation, retirement, and aggregate
chargen-suspension events, stopping exactly before the panorama-ready marker.
Both ID-level and exact ESM-instance reconstruction produce the logged capture-
time count of 168 residents. Of 121 owned references within 2048 units of the
final camera, 119 are resident; Fargoth and one fatigue barrel have not yet
entered the scene.

The same exact-instance audit finds 39 eligible extended-scenery references
inside a 0.75-radian camera half-angle. Twenty-four are resident and fifteen
are absent. The missing set is ordinary exterior scenery: terrain rocks,
trees, grass, ferns, and one platform end, from 3148 to 3741 units away.

The capture-time update is not memory blocked: it has 16,293,888 bytes
available. The scene has already exceeded its 160-resident stationary target,
and camera yaw changes alone do not refresh the far working set. Later route
movement reaches 186 residents and records `memory_blocked=1` with 8,167,424
bytes available against the preserved 8,388,608-byte floor, a 221,184-byte
shortfall. Lowering the floor would weaken the physical-PS3 crash boundary and
is not selected.

## Boundary

This is RPCS3 and owned-content diagnostic evidence. It does not prove a
complete single-player world, TES3MP, or physical-PS3 behavior. Both visible-
world gates remain open and no hardware package is created or requested.

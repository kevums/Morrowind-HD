# ADR 0261: Localize the first keyframe cache miss to retained parse storage

## Context

WP-1084 found that the shared `xbase_anim.kf` lookup accounts for about 97.8%
of the three required Census Office NPCs' base-animation growth. WP-1085 split
the first actor's cache miss across holder allocation, raw NIF parsing,
`loadKf` conversion, raw-file scope exit, and cache insertion. It retained all
three actors, their appearance and equipment, WP-1082's early SceneManager
cache clear, and the 4096/2048 geometry and texture cache capacities.

## Decision

Treat parse-phase storage retained by the converted keyframe holder as the next
primary memory target. The cold and warm measurements agree within 112 bytes:

- total keyframe lookup growth: 3,557,536 and 3,557,488 bytes;
- raw NIF parse growth: 3,499,376 and 3,499,296 bytes (about 98.4%);
- `loadKf` conversion growth: 122,384 and 122,352 bytes;
- raw-file scope-exit recovery: 74,416 and 74,352 bytes;
- cache-insertion growth: 128 bytes;
- peak growth: 3,631,824 and 3,631,712 bytes at `load_kf_ready`.

The door guard performs the cache miss and the captain and class-choice NPCs
perform exact cache hits. Nearly the entire parse-phase allocation remains
after the local raw-file scope exits, so cache insertion and the small
conversion increment cannot provide the multi-megabyte recovery needed by the
rest of the office and exterior. Inspect the converted controller graph and
replace unneeded retained parsed-record ownership with compact independent
runtime storage. Keep the WP-1048 binary32 quaternion-key representation.

## Consequences

WP-1085 is measurement-only and does not repair the allocation failures. Both
accepted runs reached all three office actor brackets, the canonical guard and
door route markers, and the expected 4096/2048 cache capacities. Both later
timed out before completing the office/class route and contained recovered
allocation failures and two fatal diagnostic lines. Neither is a single-player
product pass.

No hardware package is created and no hardware test is requested. RPCS3 is
implementation evidence only. Populated exterior, functional office,
character creation, native-menu load, ordinary single-player, physical-PS3
single-player, and TES3MP start-to-visible-world remain open.

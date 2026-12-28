# ADR 0258: Retain early office scene-cache reclamation

## Context

WP-1081 proved that waiting until `loadCell` returns is too late because the
current allocation failure occurs while destination references are still being
inserted. WP-1082 moved the same SceneManager-only clear to the end of the
`chargen class` NPC constructor. This follows assembly of the door guard,
captain, and class-choice NPCs but precedes later office objects.

The optimization preserves every live clone `Resource::TemplateRef`, actor,
body part, item of equipment, image and keyframe cache, parsed NIF resource,
world reference, and the 4096/2048 native cache capacities.

## Decision

Retain the early SceneManager-only cache clear on PS3. It consistently returns
a small but useful amount of heap to the allocator at the active loading peak:
309,584 bytes in the cold measurement and 309,472 bytes in the warm
confirmation. Both runs reached the engine loop and cell-activation markers at
43.063 and 43.092 simulated FPS, respectively, with no terminal fatal lines.

The process-level available-memory syscall remained at 2,138,112 bytes and
`malloc_trim` returned no additional memory to the operating system. That does
not negate the allocator benefit: the same arena's free space increased by the
exact decrease in used heap and is immediately reusable by later office loads.

This result also proves that cache-map ownership is not the multi-megabyte
owner measured by WP-1080. Live attachment references retain nearly all of the
source templates. The next optimization will omit only the extra whole-template
reference on PS3 skeleton attachment handles; each cloned rig node keeps the
`TemplateRef` installed by `SceneManager::cloneNode` for shallow-copy safety.

## Consequences

The bounded clear adds a stable ~302 KiB of allocator margin without reducing
content or cache capacities. The absence of terminal failure in these two runs
is encouraging but is not sufficient to claim the office or ordinary
single-player gate complete: recovered allocation failures remain and the
scripted class-choice route did not complete.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. Exterior population, functional office and
character-creation completion, native menu load, ordinary single-player,
physical-PS3 single-player, and TES3MP start-to-visible-world remain open.

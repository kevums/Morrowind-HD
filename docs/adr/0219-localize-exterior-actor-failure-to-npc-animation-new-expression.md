# ADR 0219: Localize the exterior actor failure to the NpcAnimation new expression

- Status: accepted emulator diagnostic
- Date: 2026-08-26
- Work package: WP-1040
- Production target behavior changed: no

## Context

WP1039 proved that the settled exterior TES3MP remote actor reaches
`Npc::insertObjectRendering -> Objects::insertNPC` and throws before returning.
`Objects::insertNPC` still included base-node insertion, actor-mask assignment,
type selection, animation construction, object-map insertion, and listener
attachment.

WP1040 retained the WP1038 and WP1039 outer traces and added a player-only trace
inside `Objects::insertNPC`. The accepted run completed `insertBegin`, actor-mask
assignment, and selection of the ordinary NPC branch. It emitted
`exception:npc_animation_construction` with `std::bad_alloc`; object-map
insertion and both listeners were never entered.

The innermost memory samples fell from 3,645,440 to 2,859,008 bytes, again a
786,432-byte difference. Compared with WP1039, the WP1040 diagnostic image
shifted both absolute samples down by 655,360 bytes. The absolute values are
therefore instrumentation-specific; only their ordering and repeated delta are
used here.

## Decision

Classify the immediate failure boundary as the ordinary
`new NpcAnimation(ptr, baseNode, mResourceSystem)` expression.

Do not yet classify a constructor-body function or asset load as the cause. A
C++ new expression includes raw object allocation, `Animation` and
`ActorAnimation` base construction, `NpcAnimation` member initialization, and
the `NpcAnimation` constructor body.

WP1041 will distinguish those layers and then trace the reached layer's ordered
allocations. Production memory or rendering policy will not change until that
diagnostic identifies a defensible repair boundary.

## Consequence

Base-node creation, actor-mask assignment, NPC type selection, object-map
insertion, and listener attachment are no longer competing immediate causes.
The next diagnostic can focus on the allocation/construction stack shared by
ordinary NPC rendering.

No hardware package or test is requested. This is RPCS3 implementation
evidence and does not close sustained TES3MP, visually correct gameplay, or
either physical start-to-visible-world gate.

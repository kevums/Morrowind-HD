# ADR 0256: Localize office part-attachment retention to template loads

## Context

WP-1079 showed that visible equipment, body, head, and hair attachments own
essentially all of `NpcAnimation::updateParts` retention for the door guard,
captain, and class-choice actors in `Seyda Neen, Census and Excise Office`.
WP-1080 followed each of the 53 individual attachments through
`NpcAnimation::addOrReplaceIndividualPart`, `ActorAnimation::attach`, and
`SceneUtil::attach`. It bracketed template lookup, rig and node cloning, bone
attachment, holder setup, sound, glow, and controllers with 20 ordered layers.

The diagnostic is PS3-only and measurement-only. It does not change attachment
order, appearance, equipment, actors, cache capacities, or world content. Two
accepted warm RPCS3 runs each produced 1,610 records, 805 complete pairs, zero
unpaired begins, and all 20 layers across the same 53 attachment sequences.

## Decision

Retain WP-1080 as measurement evidence, remove its active telemetry, and keep
the WP-1068 implementation baseline for the next experiment.

Template lookup and first-time template loading are the dominant owner. The
two accepted runs attribute 3,184,848 and 3,184,816 bytes to template lookup
out of 3,698,096 and 3,698,176 attachment bytes, respectively: 86.12 percent
in both runs. Rig clones retain about 404 KiB (10.93 percent), node clones
about 82 KiB (2.22 percent), and all remaining measured work less than 27 KiB
(0.73 percent).

The next optimization therefore targets bounded template-cache lifetime, not
suppression of clones, actors, body parts, or equipment. A cloned scene node
holds `Resource::TemplateRef` ownership of its source template, so the next
experiment must first prove the exact `clearCache` ownership semantics and
then reclaim only cache ownership at a safe actor-assembly or cell-batch
boundary. Live attachment references must remain valid, and repeated parsing
must not replace one memory failure with unacceptable loading cost.

The separate base `addAnimSource` branch identified by WP-1078 remains pending
after this independently testable cache-lifetime experiment.

## Consequences

Clone suppression would attack only about 13.15 percent of this measured
footprint and risks visible regressions, so it is rejected as the primary
fix. Template-cache reclamation can be tested independently against the same
office route, appearance, cache-capacity, and performance gates.

The initial cold run is compile-only evidence and is excluded because it did
not reach the office trace. Both accepted warm runs completed every WP-1080
measurement and passed the established RPCS3 FPS floor, then later terminated
on `std::bad_alloc`. The measurement gate passed, but the runtime/product gate
did not. This is not evidence of ordinary single-player functionality.

No hardware package is created and no physical test is requested. RPCS3 is
implementation evidence only. The exterior beyond the retained corridor,
office survival through later loading, character-creation completion, native
menu load, ordinary single-player, physical-PS3 single-player, and TES3MP
start-to-visible-world gates remain open.
